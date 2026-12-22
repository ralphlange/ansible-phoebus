"""Check that the service roles work with the basic roles they depend on."""
import os
import time

import pytest

ROLE = os.environ["SERVICE_ROLE"]
# role: systemd unit, JDK version, TCP port, needs Elasticsearch
UNIT, JDK, PORT, ELASTICSEARCH = {
    "phoebus_services_kafka": ("phoebus_services_kafka", "21", 9092, False),
    "phoebus_services_tomcat": ("tomcat", "21", 7070, False),
    "phoebus_services_phoebus_web_runtime": ("tomcat", "21", 7070, False),
    "phoebus_services_recceiver": ("phoebus_services_recceiver", "21", 5064, False),
    "phoebus_services_phoebus_olog": ("phoebus_services_phoebus_olog", "25", 4180, True),
    "phoebus_services_cf": ("phoebus_services_cf", "21", 8080, True),
}[ROLE]


def test_service_answers(host):
    deadline = time.monotonic() + 180
    while not host.run(f"ss -Hltn 'sport = :{PORT}'").stdout.strip():
        assert time.monotonic() < deadline, host.run(
            f"systemctl status {UNIT}; journalctl -n 50 -u {UNIT};"
            " tail -n 50 /opt/epics-tools/services/*/console.log").stdout
        time.sleep(3)
    assert host.service(UNIT).is_running


def test_runs_on_the_jdk_of_the_java_role(host):
    jdk = host.file(f"/opt/epics-tools/lib/jvm/jdk-{JDK}").linked_to
    executables = host.run("for p in $(pgrep -x java); do readlink /proc/$p/exe; done").stdout.split()
    assert f"{jdk}/bin/java" in executables


@pytest.mark.skipif(not ELASTICSEARCH, reason="does not use Elasticsearch")
def test_requires_elasticsearch(host):
    assert host.service("elasticsearch").is_running
    requires = host.check_output(f"systemctl show -p Requires --value {UNIT}").split()
    assert "elasticsearch.service" in requires
