# Molecule tests for the java role

The scenarios run in a container with systemd (see `TESTING.md` in the
collection root) and share playbooks and tests:

- `default` tests `java_install_method: archive`. `prepare.yml` installs an
  older JDK 25, which `converge.yml` updates while adding JDK 21.
- `package` tests `java_install_method: package` with JDK 25.

| Test | Checks |
|---|---|
| `test_jdk_compiles_and_runs` | every JDK compiles and runs a program, and is the right version |
| `test_jdk_is_owned_by_root` | the JDK belongs to root and nobody else can write to it |
| `test_login_shells_use_the_selected_jdk` | `JAVA_HOME` and `PATH` follow `java_profile_version` |
| `test_update_replaced_the_older_release` | `jdk-25` points to the new release (archive) |
| `test_no_archives_left_behind` | downloads are removed (archive) |
| `test_ca_certificate_is_trusted` | the configured CA certificate is in the trust stores (archive) |
| `test_jdk_is_the_packaged_one` | `jdk-25` points to the distribution's JDK (package) |
