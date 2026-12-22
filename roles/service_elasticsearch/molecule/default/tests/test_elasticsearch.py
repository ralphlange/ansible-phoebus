"""Functional tests for the service_elasticsearch role."""
import json
import os

import pytest

ES_URL = "http://127.0.0.1:9200"
ROOT = "/opt/epics-tools/services/elasticsearch"
PACKAGE = os.environ["INSTALL_METHOD"] == "package"
CONF = "/etc/elasticsearch" if PACKAGE else f"{ROOT}/config"
HOME = "/usr/share/elasticsearch" if PACKAGE else f"{ROOT}/release"
DATA = "/var/lib/elasticsearch" if PACKAGE else f"{ROOT}/data"
LOGS = "/var/log/elasticsearch" if PACKAGE else f"{ROOT}/logs"


def es(host, method, path, body=None):
    """Send a request to Elasticsearch, return the decoded JSON reply."""
    cmd = f"curl -sS -X {method} '{ES_URL}{path}'"
    if body is not None:
        cmd += f" -H 'Content-Type: application/json' -d '{json.dumps(body)}'"
    result = host.run(cmd)
    assert result.succeeded, result.stderr
    return json.loads(result.stdout)


def node_info(host):
    return next(iter(es(host, "GET", "/_nodes/_local")["nodes"].values()))


def test_service_is_running_and_enabled(host):
    service = host.service("elasticsearch")
    assert service.is_running
    assert service.is_enabled


def test_runs_as_unprivileged_user(host):
    processes = host.process.filter(comm="java")
    assert processes
    assert {p.user for p in processes} <= {"elasticsearch", "elastic+"}


@pytest.mark.parametrize("port", [9200, 9300])
def test_listens_on_localhost_only(host, port):
    out = host.check_output(f"ss -Hltn 'sport = :{port}'")
    addresses = [line.split()[3].rsplit(":", 1)[0] for line in out.splitlines()]
    assert addresses
    assert all("127.0.0.1" in address for address in addresses), addresses


def test_was_updated(host):
    # prepare.yml installed 8.19.26
    assert es(host, "GET", "/")["version"]["number"] == "8.19.27"


def test_data_survived_the_update(host):
    doc = es(host, "GET", "/molecule-before-update/_doc/1")
    assert doc["_source"]["pv"] == "molecule:before"


def test_index_and_search_a_document(host):
    es(host, "PUT", "/molecule-test/_doc/1?refresh=true", {"severity": "MAJOR"})
    found = es(host, "POST", "/molecule-test/_search",
               {"query": {"match": {"severity": "MAJOR"}}})
    assert found["hits"]["total"]["value"] == 1
    assert es(host, "DELETE", "/molecule-test")["acknowledged"]


def test_configuration_is_in_effect(host):
    info = node_info(host)
    assert info["settings"]["cluster"]["name"] == "phoebus-elasticsearch"
    assert info["settings"]["path"]["logs"] == LOGS
    assert info["settings"]["action"]["destructive_requires_name"] == "false"
    assert info["jvm"]["mem"]["heap_max_in_bytes"] == 512 * 1024 * 1024
    assert sorted(info["roles"]) == ["data", "ingest", "master"]


def test_runs_on_the_selected_java(host):
    info = node_info(host)
    assert info["jvm"]["using_bundled_jdk"] is not PACKAGE


def test_logs_are_in_the_log_directory(host):
    files = host.file(LOGS).listdir()
    assert "phoebus-elasticsearch.log" in files
    assert "gc.log" in files


def test_service_cannot_change_release_and_configuration(host):
    paths = [CONF, HOME, f"{HOME}/bin/elasticsearch", f"{HOME}/lib",
             f"{CONF}/elasticsearch.yml"]
    if not PACKAGE:
        # Elastic's package lets the service's group write to this one
        paths.append(f"{CONF}/jvm.options")
    for path in paths:
        cmd = host.run(
            f"setpriv --reuid=elasticsearch --regid=elasticsearch --clear-groups test -w {path}"
        )
        assert cmd.rc == 1, f"{path}: {cmd.stderr}"


def test_configuration_and_data_are_private(host):
    for path in (f"{CONF}/elasticsearch.yml", f"{CONF}/elasticsearch.keystore", DATA):
        assert not host.file(path).mode & 0o007, path
