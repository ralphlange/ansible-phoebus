# Molecule tests for the svc_alarm role

The `default` scenario runs in a container with systemd (see `TESTING.md` in
the collection root):

- `prepare.yml` sets up what the role expects to find: Java
  (`phoebus_dependencies`), Kafka (`phoebus_services_kafka`), Elasticsearch
  (`phoebus_services_elasticsearch`), and the alarm logger and alarm config
  logger (and the alarm server) built from Phoebus v6.0.0 sources, in the
  `phoebus_tools` layout.
- `converge.yml` applies the role with its defaults: the alarm server comes
  from Maven Central. The CLI wrapper is installed. The role's own
  verification checks that the services come up.
- Molecule checks idempotence.
- `side_effect.yml` applies the role again with `alarm_server_source: local`.
  That replaces the installed alarm server with the local build and restarts
  it.
- Molecule then runs the tests in `default/tests/test_alarm.py`.

The end-to-end tests import an alarm configuration (`alarm-server -import`)
with one PV that never connects, so the alarm server raises a
"Disconnected" alarm, and follow it through the system:

| Test | Checks |
|---|---|
| `test_service_is_running_and_enabled` | `alarm-server`, `alarm-logger` and `alarm-config-logger` are running and enabled |
| `test_service_runs_as_its_own_unprivileged_user` | each service's main process is `java`, running under its own non-root account with a nologin shell |
| `test_service_is_sandboxed` | `ProtectSystem=strict`, `NoNewPrivileges`, `PrivateTmp` are in effect |
| `test_release_files_are_read_only_for_the_services` | jars, release directory, preferences and units are owned by root and not group/world-writable |
| `test_alarm_server_is_from_the_local_build` | after `side_effect.yml`, the installed alarm server is the locally built release |
| `test_no_service_account_owns_release_files` | no file below the installation root belongs to a service account |
| `test_properties_with_credentials_are_not_world_readable` | the logger and config logger properties are `0640 root:<service group>` |
| `test_no_procserv_consoles` | no procServ, nothing listening on the old console ports |
| `test_config_logger_has_no_remote` | the config logger does not push to the built-in placeholder remote |
| `test_alarm_server_created_its_topics` | Kafka has the `Accelerator`, `AcceleratorCommand` and `AcceleratorTalk` topics |
| `test_logger_rest_api_reports_elasticsearch_connected` | the alarm logger's REST API (port 9000) reports Elasticsearch as connected |
| `test_exported_config_contains_imported_pv` | `alarm-server -export` returns the imported PV |
| `test_config_change_is_logged_to_elasticsearch` | the configuration message reaches the `accelerator_alarms_config*` index |
| `test_alarm_is_logged_to_elasticsearch` | the alarm (state) message reaches the `accelerator_alarms_state*` index |
| `test_alarm_is_served_by_the_logger_rest_api` | `/search/alarm` on the alarm logger returns the alarm |
| `test_config_change_is_committed_to_git` | the config logger committed the imported PV to its git repository |
