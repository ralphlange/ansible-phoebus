# java

Installs one or more JDKs for the Phoebus services and tools.

Whichever way a JDK is installed, it is available as
`/opt/epics-tools/lib/jvm/jdk-<major version>`. Roles that need Java use that
path and don't have to know about the installation method.

## Installation methods

| `java_install_method` | |
|---|---|
| `archive` (default) | Eclipse Temurin, downloaded and unpacked into `<java_jvm_dir>/temurin-<release>`. x86_64 and aarch64. |
| `package` | The distribution's OpenJDK, installed with apt or dnf. |

JDK packages in the supported distributions:

| | 21 | 25 |
|---|---|---|
| Rocky Linux 9 | yes | yes |
| Fedora 44 | no | yes |
| Debian 13 | yes | yes |
| Ubuntu 26.04 | yes | yes |

`archive` installs a new release next to the old one and then switches the
link, so running services are not disturbed (restart them to use the new
release). Old releases are not removed.

## Usage

```yaml
- hosts: all
  roles:
    - role: org.phoebus.java
      vars:
        java_versions: ["21", "25"]
```

A role that needs Java can list it in its `meta/main.yml`:

```yaml
dependencies:
  - role: java
    vars:
      java_versions: ["25"]
```

Several roles can ask for different versions; they are installed side by side.
Most roles of this collection use Java 21, for which Fedora 44 has no package,
so they need the `archive` method there.

Installation and configuration can be run separately, with `tasks_from:
install` and `tasks_from: configure`:

```yaml
- ansible.builtin.include_role:
    name: org.phoebus.java
    tasks_from: install
```

## Variables

All variables are described in `meta/argument_specs.yml`, defaults are in
`defaults/main.yml`. The most important ones:

| Variable | Default | |
|---|---|---|
| `java_install_method` | `archive` | `archive` or `package` |
| `java_versions` | `["25"]` | major versions to install |
| `java_releases` | | Temurin release for each major version |
| `java_archive_checksums` | `{}` | pin checksums; default: the checksum file published with the release |
| `java_profile_version` | `""` | version for `JAVA_HOME` and `PATH` in login shells, set when it is one of `java_versions` |
| `java_ca_certificates` | `[]` | CA certificates for the JDK trust stores (`archive` only) |

The packaged JDKs use the system's trust store. Add CA certificates there.

## Requirements

- `archive`: `tar`, `gzip` and CA certificates on the target host, `openssl`
  for `java_ca_certificates`
- `package` on Fedora: `python3-libdnf5`

## Migrating from phoebus_dependencies

This role and `maven` replace `phoebus_dependencies`, which unpacked JDKs into the directory
`/opt/epics-tools/lib/jvm/jdk-<version>`, where this role needs a link. The
role refuses to replace such a directory; remove it first. The files now belong
to root instead of `csstudio`.

## Tests

See `molecule/README.md`.
