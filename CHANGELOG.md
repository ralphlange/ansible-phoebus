# Changelog

## Unreleased

### Breaking changes
- The `phoebus_services_phoebus_alarm` role is replaced by the new `svc_alarm` role
  (`org.phoebus.svc_alarm`). Variables are prefixed `alarm_` (e.g.
  `phoebus_services_phoebus_alarm_config` -> `alarm_config_name`, Kafka
  server/port -> `alarm_kafka_server: host:port`), services are named
  `alarm-server`, `alarm-logger` and `alarm-config-logger` and run under
  their own accounts, files live under `/opt/epics-tools/services/alarm`.
  The role no longer pulls in `phoebus_dependencies`, `phoebus_tools`,
  Kafka and Elasticsearch; procServ is gone. See `roles/svc_alarm/README.md`.
  To migrate a host, stop and disable the old `phoebus_services_phoebus_alarm*`
  services and remove their unit files and `/opt/epics-tools/services/phoebus_alarm`
  (copy the config logger repository from `alarm_config_logger/` if needed).

### Added
- Molecule functional tests and CI (`TESTING.md`).

### Fixed
- `phoebus_dependencies` is idempotent.

## 0.1.0
- Initialize ansible-phoebus repository.
- Add Ansible Galaxy collection scaffold for org.phoebus.
- Add placeholder roles for dependencies, tools, and services.
