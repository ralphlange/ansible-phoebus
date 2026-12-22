# Testing

## Lint

`.github/workflows/lint.yml` runs `yamllint .` and `ansible-lint` on every
push and pull request. Run them locally from the collection root.

## Molecule

Roles with a `molecule/default` scenario are tested functionally with
[Molecule](https://ansible.readthedocs.io/projects/molecule/) and
[testinfra](https://testinfra.readthedocs.io/):

1. Molecule builds a container with systemd as PID 1 from the shared image
   definition `molecule/systemd/Dockerfile.j2`. The container is
   privileged and shares the host's cgroup namespace. Services really start,
   exactly as on a VM.
2. `prepare.yml` sets up anything the role expects to exist already, such
   as accounts and dependent services.
3. `converge.yml` applies the role under test.
4. Molecule's idempotence step applies the role again and fails if any task
   reports a change.
5. The testinfra tests in `molecule/default/tests/` check the result.
   Each role's `molecule/README.md` lists them.

`.github/workflows/molecule.yml` runs every scenario on Rocky Linux 9,
Fedora 44, Debian 13 and Ubuntu 26.04, the distributions supported by the
EPICS Training-VM. To add a role, give it a `molecule/default` scenario (copy an
existing one) and add it to the workflow's `role` matrix.

Roles that can install from the distribution's packages have a second scenario,
`package`, for that. Exclude it in the matrix for roles that don't.

The scenario `molecule/services` in the collection root applies one of the
service roles, selected with `SERVICE_ROLE`, together with the roles it depends
on, and checks that the service comes up. It runs on Rocky Linux 9 only and
without the idempotence check, as these roles restart their services every time:

```bash
SERVICE_ROLE=phoebus_services_kafka molecule test --scenario-name services
```

### Running locally

You need Docker, or Podman with its Docker-compatible socket (rootful,
because the systemd containers are privileged).

```bash
python3 -m venv ~/venvs/molecule
. ~/venvs/molecule/bin/activate
pip install -r requirements-test.txt

cd roles/<role>
molecule test                                   # Rocky Linux 9 (default)
MOLECULE_DISTRO=ubuntu:26.04 molecule test      # another distribution
molecule test --scenario-name package           # another scenario
```

While working on a role, `molecule converge` and `molecule verify` keep the
container. `molecule login` opens a shell in it, and `molecule destroy`
removes it.
