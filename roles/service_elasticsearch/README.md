# service_elasticsearch

Installs, configures and runs Elasticsearch 8 as the systemd service
`elasticsearch`, for the Phoebus services that need it.

Phoebus 6 uses the Elasticsearch 8 Java client, which does not support a 9.x
server.

## Installation methods

| | `archive` (default) | `package` |
|---|---|---|
| Source | release archive from elastic.co | Elastic's apt/dnf repository (the distributions have no package) |
| Version | `elasticsearch_version` | newest 8.x at installation, or `elasticsearch_package_version` |
| Release files | `<elasticsearch_root>/release` | `/usr/share/elasticsearch` |
| Configuration | `<elasticsearch_root>/config` | `/etc/elasticsearch` |
| Data | `<elasticsearch_root>/data` | `/var/lib/elasticsearch` |
| Logs | `<elasticsearch_root>/logs` | `/var/log/elasticsearch` |

`elasticsearch_root` is `/opt/epics-tools/services/elasticsearch`. The data and
log directories can be changed with `elasticsearch_data_dir` and
`elasticsearch_logs_dir`.

With `archive`, a new version is unpacked next to the old one, then `release`
is switched to it and the service restarted. Old versions are not removed.

The role refuses to change the method on a host that already has an
installation, as that would start an empty Elasticsearch next to the existing
data.

## Usage

```yaml
- hosts: all
  roles:
    - role: org.phoebus.service_elasticsearch
      vars:
        elasticsearch_heap_size: 4g
```

Java is not required: Elasticsearch comes with its own JDK. To use another
one, e.g. from the `java` role, set `elasticsearch_java_home`.

The three steps can be run separately with `tasks_from: install`, `configure`
and `service`. To prepare an image, use `elasticsearch_manage_service: false`,
which installs and configures Elasticsearch without starting it.

## Security

- Elasticsearch listens on localhost only, without authentication or TLS.
  Before changing `elasticsearch_network_host`, restrict access with a
  firewall or enable security: anyone who can reach it has full access.
- The `elasticsearch_*_enabled` security variables only switch the features
  on. Set up passwords and certificates separately, with
  `elasticsearch_extra_settings` for further settings.
- Release files and `elasticsearch.yml` belong to root and are read-only for the
  service.
- `archive`: the same goes for all configuration files except the keystore, and
  the systemd unit is sandboxed so that the service can only write to its data
  and log directories.
- `package`: the unit and the permissions of the other configuration files are
  Elastic's. The service account can write to some of them, e.g. `jvm.options`.

## Clusters

Run the role on every node, with `elasticsearch_network_host` set to an address
the other nodes can reach:

```yaml
elasticsearch_cluster_name: phoebus-es
elasticsearch_discovery_type: ""
elasticsearch_seed_hosts: ["10.0.1.11:9300", "10.0.1.12:9300", "10.0.1.13:9300"]
# Only until the cluster has formed
elasticsearch_initial_master_nodes: [es1, es2, es3]
```

Clusters are not covered by the Molecule tests.

## Variables

All variables are described in `meta/argument_specs.yml`, defaults are in
`defaults/main.yml`.

## Requirements

- `archive`: `tar`, `gzip` and CA certificates on the target host
- `package` on Fedora: `python3-libdnf5`

## Migrating from phoebus_services_elasticsearch

Both roles use port 9200 and the same root directory, so they can't be used on
the same host. To migrate, stop and disable `phoebus_services_elasticsearch`,
remove its unit file and the `release` directory, change the owner of `data`
and `logs` recursively to `elasticsearch` (created by `tasks_from: install`),
then apply this role. Back up the data first; this migration is not tested.

## Tests

See `molecule/README.md`.
