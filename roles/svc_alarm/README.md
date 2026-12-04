# svc_alarm

Installs the Phoebus alarm services as systemd services:

- **alarm server** (`alarm-server`): monitors the PVs of an alarm configuration
  and publishes the alarm states through Kafka. It creates its Kafka topics
  (`<config>`, `<config>Command`, `<config>Talk`) itself at startup.
- **alarm logger** (`alarm-logger`): stores the alarm messages in
  Elasticsearch. Its REST API serves the Phoebus "Alarm Log" table.
- **alarm config logger** (`alarm-config-logger`): records every change of the
  alarm configuration in a git repository, optionally pushed to a remote.

Each component is installed when its `alarm_<component>_enabled` is true
(default: all three). A disabled component is left alone, not removed, so
the role can be applied several times with different components enabled,
e.g. on different hosts.

## Requirements

The role has no role dependencies. It expects:

- **Java 21 or newer** at `alarm_java_home`, e.g. from `phoebus_dependencies`.
- **Kafka** at `alarm_kafka_server`, e.g. from `phoebus_services_kafka`.
  Set `alarm_kafka_unit` when it runs on the same host.
- **Elasticsearch** (8.x) at `alarm_logger_es_urls` for the alarm logger, e.g.
  from `phoebus_services_elasticsearch`. Set `alarm_elasticsearch_unit` when
  it runs on the same host.
- **A Phoebus build** for the alarm logger and alarm config logger, e.g. from
  `phoebus_tools`. Maven Central only has their plain jars, without
  dependencies, which don't run on their own. The default
  `alarm_*_local_dir` paths match the `phoebus_tools` build.

The role checks for Java and for the artifacts and fails early if they're
missing.

## Artifacts

| Component | `url` source | `local` source |
|---|---|---|
| alarm server | default: release from Maven Central (`alarm_server_version`), verified against `alarm_server_checksum` | newest `service-alarm-server-*-bin.tar.gz` in `alarm_server_local_dir` |
| alarm logger | `alarm_logger_url` + `alarm_logger_checksum` (a Spring Boot jar you host) | default: newest `service-alarm-logger-*.jar` in `alarm_logger_local_dir` |
| alarm config logger | `alarm_config_logger_url` + `alarm_config_logger_checksum` | default: newest `service-alarm-config-logger-*.jar` in `alarm_config_logger_local_dir` |

Installed artifacts are replaced, and the service restarted, exactly when
their content changes (a new version, or a rebuild of a local SNAPSHOT).
Repeated runs change nothing.

## Layout and security

```text
/opt/epics-tools/services/alarm         root:root, read-only for the services
├── alarm-server/                       unpacked release (jar + lib/)
├── alarm-logger/alarm-logger.jar
├── alarm-config-logger/alarm-config-logger.jar
├── conf/
│   ├── alarm-server.ini                Phoebus preferences       0644
│   ├── alarm-logger.properties         may hold the ES password  0640 root:alarm-logger
│   ├── alarm-config-logger.properties  may hold the git password 0640 root:alarm-config-logger
│   └── <component>-kafka.properties    only with alarm_kafka_properties, 0640
└── downloads/
/var/lib/alarm-server                   state directories (Java/Phoebus preferences,
/var/lib/alarm-logger                   config logger git repository), owned by
/var/lib/alarm-config-logger            the service accounts, 0750
/etc/systemd/system/alarm-*.service
```

- Each component runs under its own unprivileged system account (nologin).
- The units are sandboxed (`ProtectSystem=strict`, `ProtectHome`,
  `PrivateTmp`, `NoNewPrivileges`, ...). A service can write only to its
  state directory. Set `alarm_systemd_sandboxing: false` if your environment
  can't handle that.
- Credentials (Elasticsearch, git remote, Kafka SASL) go into the
  properties files above, never onto command lines, which every local user
  can read. Note that the alarm logger logs its properties at startup,
  including the Elasticsearch password, into the journal.
- No procServ: the services run with `-noshell` and log to the journal
  (`journalctl -u alarm-server`). Operators use the CLI wrapper
  (`alarm_server_install_wrapper`) for `-import`/`-export`.
- The alarm logger's REST API is unauthenticated and listens on all
  interfaces by default, because Phoebus clients on other hosts need it.
  Restrict it with `alarm_logger_listen_address` or a firewall if needed.
- Email notifications go to `alarm_mail_host` (default `localhost`, i.e. a
  local relay). The Phoebus built-in default would be BNL's relay.

## Variables

All variables, with types and defaults, are in `defaults/main.yml` and
`meta/argument_specs.yml`. The most important ones:

| Variable | Default | |
|---|---|---|
| `alarm_config_name` | `Accelerator` | alarm configuration (= Kafka topic) |
| `alarm_kafka_server` | `localhost:9092` | Kafka bootstrap servers |
| `alarm_kafka_properties` | `{}` | extra Kafka client settings (SASL/TLS) |
| `alarm_java_home` | `/opt/epics-tools/lib/jvm/jdk-21` | Java 21+ |
| `alarm_manage_services` | `true` | false: install only, don't start (image builds) |
| `alarm_kafka_unit`, `alarm_elasticsearch_unit` | `""` | local units to order after |
| `alarm_{server,logger,config_logger}_enabled` | `true` | which components to install |
| `alarm_{server,logger,config_logger}_service_name` / `_user` | `alarm-server`, ... | unit and account names |
| `alarm_server_source` / `alarm_server_version` | `url` / `6.0.0` | where the alarm server comes from |
| `alarm_ca_addr_list`, `alarm_pva_addr_list` | `""` (auto) | PV name resolution of the alarm server |
| `alarm_server_preferences` | `{}` | further Phoebus preferences |
| `alarm_server_install_wrapper` | `false` | install `/usr/local/bin/alarm-server` |
| `alarm_logger_port` | `9000` | REST API port (Phoebus client default) |
| `alarm_logger_es_urls` | `[http://localhost:9200]` | Elasticsearch nodes |
| `alarm_config_logger_remote_url` | `""` | git remote to push to; empty: local only |

## Example

```yaml
- name: Alarm services
  hosts: alarm
  become: true
  roles:
    - role: org.phoebus.phoebus_dependencies
    - role: org.phoebus.phoebus_services_kafka
      vars:
        phoebus_services_kafka_cluster_id: "<generated id>"
    - role: org.phoebus.phoebus_services_elasticsearch
    - role: org.phoebus.phoebus_tools
    - role: org.phoebus.svc_alarm
      vars:
        alarm_config_name: Accelerator
        alarm_ca_addr_list: "10.0.1.255"
        alarm_ca_auto_addr_list: false
        alarm_kafka_unit: phoebus_services_kafka.service
        alarm_elasticsearch_unit: phoebus_services_elasticsearch.service
        alarm_server_install_wrapper: true
```

Alarm server only, with Kafka elsewhere, as part of another playbook:

```yaml
- name: Alarm server
  ansible.builtin.include_role:
    name: org.phoebus.svc_alarm
  vars:
    alarm_logger_enabled: false
    alarm_config_logger_enabled: false
    alarm_kafka_server: kafka1.example.org:9092,kafka2.example.org:9092
    alarm_java_home: /usr/lib/jvm/java-21
```

## Limitations

- One alarm configuration per alarm server. For several configurations,
  apply the role once per configuration, with distinct service names,
  accounts and settings files.
- The alarm config logger has no `-noshell` option and exits at the end of
  its input, so the unit feeds it the output of `sleep infinity` as input.
  When it is killed during a git commit, it leaves a stale `index.lock`
  and fails at every later start, so the unit removes stale locks before
  starting.

## Tests

See `molecule/README.md`.
