# Molecule tests for the service_elasticsearch role

The scenarios run in a container with systemd (see `TESTING.md` in the
collection root) and share playbooks and tests. `prepare.yml` installs an
older Elasticsearch and stores a document, `converge.yml` updates it.

- `default` tests `elasticsearch_install_method: archive`, on the JDK that comes
  with Elasticsearch.
- `package` tests `elasticsearch_install_method: package`, on a JDK from the
  `java` role.

| Test | Checks |
|---|---|
| `test_service_is_running_and_enabled` | the service runs and starts at boot |
| `test_runs_as_unprivileged_user` | it runs as `elasticsearch` |
| `test_listens_on_localhost_only` | both ports are only open on localhost |
| `test_was_updated` | the new version is running |
| `test_data_survived_the_update` | the document from `prepare.yml` is still there |
| `test_index_and_search_a_document` | storing and searching works |
| `test_configuration_is_in_effect` | cluster name, roles, heap size, log directory and extra settings are in effect |
| `test_runs_on_the_selected_java` | bundled JDK or `elasticsearch_java_home` |
| `test_logs_are_in_the_log_directory` | Elasticsearch and garbage collector logs |
| `test_service_cannot_change_release_and_configuration` | the service account can't write to the release, `elasticsearch.yml` and (archive) `jvm.options` |
| `test_configuration_and_data_are_private` | other users can't read the configuration, keystore and data |
