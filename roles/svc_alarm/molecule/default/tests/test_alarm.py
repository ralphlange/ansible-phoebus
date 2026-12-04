"""Functional tests for the svc_alarm role: alarm server, alarm logger and
alarm config logger with Kafka and Elasticsearch, end to end."""
import json
import re
import time

import pytest

CONFIG = "Accelerator"
KAFKA = "localhost:9092"
KAFKA_BIN = "/opt/epics-tools/services/kafka/release/bin"
JAVA_HOME = "/opt/epics-tools/lib/jvm/jdk-21"
ES_URL = "http://127.0.0.1:9200"
LOGGER_URL = "http://127.0.0.1:9000"
ROOT = "/opt/epics-tools/services/alarm"
REPO = f"/var/lib/alarm-config-logger/repo/{CONFIG}"

# service name -> account it runs as
SERVICES = {
    "alarm-server": "alarm-server",
    "alarm-logger": "alarm-logger",
    "alarm-config-logger": "alarm-config-logger",
}

# A PV that never connects: the alarm server raises a "Disconnected" alarm
TEST_PV = "molecule:alarm_test"
ALARM_CONFIG_XML = f"""<?xml version="1.0" encoding="UTF-8"?>
<config name="{CONFIG}">
  <component name="Molecule">
    <pv name="{TEST_PV}">
      <description>Molecule test PV (never connects)</description>
      <enabled>true</enabled>
      <latching>true</latching>
    </pv>
  </component>
</config>
"""


def wait_for(probe, timeout=180, interval=5):
    """Call probe() until it returns something truthy, return that."""
    deadline = time.monotonic() + timeout
    while True:
        result = probe()
        if result or time.monotonic() > deadline:
            return result
        time.sleep(interval)


def get_json(host, url, body=None):
    cmd = f"curl -sS '{url}'"
    if body is not None:
        cmd += f" -H 'Content-Type: application/json' -d '{json.dumps(body)}'"
    result = host.run(cmd)
    if not result.succeeded:
        return None
    try:
        return json.loads(result.stdout)
    except ValueError:
        return None


def es_count(host, index_pattern, field, pattern):
    reply = get_json(
        host, f"{ES_URL}/{index_pattern}/_count?ignore_unavailable=true",
        {"query": {"wildcard": {field: pattern}}},
    )
    return reply.get("count", 0) if reply else 0


@pytest.fixture(scope="module")
def imported_config(host):
    """Import the test alarm configuration with the alarm-server wrapper."""
    host.run(f"cat > /tmp/molecule_alarms.xml <<'XML'\n{ALARM_CONFIG_XML}XML")
    result = host.run("timeout 300 alarm-server -import /tmp/molecule_alarms.xml")
    assert result.succeeded, result.stdout + result.stderr
    return TEST_PV


# --- Services, accounts, files ---

@pytest.mark.parametrize("service", SERVICES)
def test_service_is_running_and_enabled(host, service):
    svc = host.service(service)
    assert svc.is_running
    assert svc.is_enabled


@pytest.mark.parametrize("service,user", SERVICES.items())
def test_service_runs_as_its_own_unprivileged_user(host, service, user):
    unit_user = host.run(f"systemctl show -p User --value {service}")
    assert unit_user.stdout.strip() == user
    # java is the main process, so systemd notices when it dies
    pid = host.run(f"systemctl show -p MainPID --value {service}").stdout.strip()
    # widen the user column: ps truncates names longer than 8 chars ("alarm-s+")
    main = host.run(f"ps -o user:32=,comm= -p {pid}").stdout.split()
    assert main == [user, "java"], main
    assert host.user(user).uid != 0
    assert host.user(user).shell.endswith("nologin")


@pytest.mark.parametrize("service", SERVICES)
def test_service_is_sandboxed(host, service):
    show = host.run(
        f"systemctl show -p ProtectSystem -p NoNewPrivileges -p PrivateTmp {service}"
    ).stdout.split()
    assert "ProtectSystem=strict" in show
    assert "NoNewPrivileges=yes" in show
    assert "PrivateTmp=yes" in show


@pytest.mark.parametrize("path", [
    f"{ROOT}/alarm-server",
    f"{ROOT}/alarm-logger/alarm-logger.jar",
    f"{ROOT}/alarm-config-logger/alarm-config-logger.jar",
    f"{ROOT}/conf/alarm-server.ini",
    "/etc/systemd/system/alarm-server.service",
    "/etc/systemd/system/alarm-logger.service",
    "/etc/systemd/system/alarm-config-logger.service",
])
def test_release_files_are_read_only_for_the_services(host, path):
    f = host.file(path)
    assert f.exists
    assert f.user == "root"
    assert f.mode & 0o022 == 0, oct(f.mode)


def test_alarm_server_is_from_the_local_build(host):
    # side_effect.yml switched the alarm server to alarm_server_source: local
    local = host.run(
        "sha256sum /opt/epics-tools/tools/phoebus/lib/phoebus/services/"
        "alarm-server/target/service-alarm-server-*-bin.tar.gz"
    )
    assert local.succeeded, local.stderr
    installed = host.file(f"{ROOT}/alarm-server/.archive-sha256").content_string
    assert local.stdout.split()[0] == installed.strip()


def test_no_service_account_owns_release_files(host):
    for user in SERVICES.values():
        found = host.run(f"find {ROOT} -user {user}")
        assert found.stdout.strip() == "", found.stdout


@pytest.mark.parametrize("name,group", [
    ("alarm-logger.properties", "alarm-logger"),
    ("alarm-config-logger.properties", "alarm-config-logger"),
])
def test_properties_with_credentials_are_not_world_readable(host, name, group):
    f = host.file(f"{ROOT}/conf/{name}")
    assert f.user == "root"
    assert f.group == group
    assert f.mode == 0o640


def test_no_procserv_consoles(host):
    assert not host.run("pgrep -x procServ").succeeded
    for port in (60046, 60047, 60048):
        assert not host.socket(f"tcp://0.0.0.0:{port}").is_listening


def test_config_logger_has_no_remote(host):
    props = host.file(f"{ROOT}/conf/alarm-config-logger.properties")
    assert props.contains("^remote.location=$")


# --- Alarm system, end to end ---

def test_alarm_server_created_its_topics(host):
    def topics():
        result = host.run(
            f"JAVA_HOME={JAVA_HOME} {KAFKA_BIN}/kafka-topics.sh"
            f" --bootstrap-server {KAFKA} --list"
        )
        return result.stdout.split() if result.succeeded else []

    expected = {CONFIG, f"{CONFIG}Command", f"{CONFIG}Talk"}
    assert wait_for(lambda: expected <= set(topics())), topics()


def test_logger_rest_api_reports_elasticsearch_connected(host):
    info = get_json(host, f"{LOGGER_URL}/")
    assert info["name"] == "Alarm logging Service"
    assert info["elastic"]["status"] == "Connected"


def test_exported_config_contains_imported_pv(host, imported_config):
    result = host.run("timeout 300 alarm-server -export /tmp/molecule_export.xml")
    assert result.succeeded, result.stdout + result.stderr
    assert host.file("/tmp/molecule_export.xml").contains(imported_config)


def test_config_change_is_logged_to_elasticsearch(host, imported_config):
    pattern = f"*{imported_config}*"
    assert wait_for(
        lambda: es_count(host, f"{CONFIG.lower()}_alarms_config*", "config", pattern)
    ), "configuration message never reached Elasticsearch"


def test_alarm_is_logged_to_elasticsearch(host, imported_config):
    pattern = f"*{imported_config}*"
    assert wait_for(
        lambda: es_count(host, f"{CONFIG.lower()}_alarms_state*", "pv", pattern)
    ), "alarm (state) message never reached Elasticsearch"


def test_alarm_is_served_by_the_logger_rest_api(host, imported_config):
    def probe():
        reply = get_json(host, f"{LOGGER_URL}/search/alarm?pv=*{imported_config}*")
        return reply if isinstance(reply, list) and reply else None

    assert wait_for(probe), "alarm logger REST API did not return the alarm"


def test_config_change_is_committed_to_git(host, imported_config):
    # One directory (with an alarm_config.json) per alarm tree node;
    # the config logger replaces the characters :|?* in names with '_'
    node = re.sub(r"[:|?*]", "_", imported_config)

    def probe():
        found = host.run(f"find {REPO} -type d -name '{node}'")
        return found.succeeded and found.stdout.strip()

    if not wait_for(probe):
        tree = host.run(f"find {REPO} -not -path '*/.git/*'").stdout
        journal = host.run("journalctl -u alarm-config-logger -n 30 --no-pager").stdout
        pytest.fail(f"{node} never showed up in {REPO}:\n{tree}\n{journal}")
    log = host.run(f"git -c safe.directory='*' -C {REPO} log --format=%s")
    assert log.succeeded, log.stderr
    assert "Alarm config update" in log.stdout
