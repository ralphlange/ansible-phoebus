# maven

Installs Apache Maven for building Phoebus software.

Whichever way Maven is installed, it is available as `/opt/epics-tools/lib/maven`.

Maven runs on the JDK in `JAVA_HOME`. The role does not install one: use the
`java` role, and set `JAVA_HOME` when calling Maven, e.g. to
`/opt/epics-tools/lib/jvm/jdk-25`.

## Installation methods

| `maven_install_method` | |
|---|---|
| `archive` (default) | The Apache release `maven_version`, downloaded from Maven Central and unpacked into `<maven_root>/apache-maven-<version>`. Old versions are not removed. |
| `package` | The distribution's Maven, installed with apt or dnf. All supported distributions (Rocky Linux 9, Fedora 44, Debian 13, Ubuntu 26.04) have a Maven 3.9. |

Notes on the packages:

- Enterprise Linux 9: the role enables the module stream `maven:3.9`, as the
  non-modular package is Maven 3.6 (`maven_package_module_stream`).
- Debian and Ubuntu: the package depends on the distribution's default JRE.

## Usage

```yaml
- hosts: all
  roles:
    - role: org.phoebus.java
    - role: org.phoebus.maven
      vars:
        maven_proxies:
          - id: site-proxy
            host: proxy.example.org
            port: 8080
            non_proxy_hosts: "localhost|*.example.org"
```

`tasks_from: install` and `tasks_from: configure` run the installation and the
configuration separately.

## Configuration

The role generates Maven's global settings (`conf/settings.xml`) with the
configured local repository, mirrors and proxies. Set `maven_manage_settings:
false` to leave that file alone. Every local user can read it, including proxy
passwords.

All variables are described in `meta/argument_specs.yml`, defaults are in
`defaults/main.yml`.

## Requirements

- `archive`: `tar`, `gzip` and CA certificates on the target host
- `package` on Fedora: `python3-libdnf5`

## Tests

See `molecule/README.md`.
