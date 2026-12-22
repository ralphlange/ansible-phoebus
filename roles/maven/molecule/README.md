# Molecule tests for the maven role

The scenarios run in a container with systemd (see `TESTING.md` in the
collection root) and share playbooks and tests. `default` tests
`maven_install_method: archive`, `package` tests `package`. Both use a JDK from
the `java` role.

| Test | Checks |
|---|---|
| `test_maven_runs_on_the_selected_jdk` | Maven 3.9 or newer runs on the JDK in `JAVA_HOME` |
| `test_install_method` | `maven` points to the unpacked release or the package |
| `test_maven_is_owned_by_root` | Maven belongs to root and nobody else can write to it |
| `test_login_shells_find_maven` | `mvn` is in `PATH` with `maven_profile` |
| `test_downloads_through_the_configured_mirror` | Maven downloads through a mirror from `maven_mirrors` |
