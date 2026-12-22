"""Functional tests for the maven role."""
import os
import re

LIB = "/opt/epics-tools/lib"
JAVA_HOME = f"{LIB}/jvm/jdk-25"
MVN = f"JAVA_HOME={JAVA_HOME} {LIB}/maven/bin/mvn --batch-mode"
PACKAGE = os.environ["INSTALL_METHOD"] == "package"


def test_maven_runs_on_the_selected_jdk(host):
    cmd = host.run(f"{MVN} --version")
    assert cmd.succeeded, cmd.stdout + cmd.stderr
    # Phoebus needs a recent Maven 3
    assert re.search(r"Apache Maven 3\.(9|[1-9]\d)\.", cmd.stdout)
    assert "Java version: 25" in cmd.stdout


def test_install_method(host):
    target = host.file(f"{LIB}/maven").linked_to
    if PACKAGE:
        assert target == "/usr/share/maven"
    else:
        assert re.fullmatch(rf"{LIB}/apache-maven-3\.[\d.]+", target)
        assert not [f for f in host.file(LIB).listdir() if f.endswith(".gz")]


def test_maven_is_owned_by_root(host):
    mvn = host.file(f"{LIB}/maven/bin/mvn")
    assert (mvn.user, mvn.group) == ("root", "root")
    assert not mvn.mode & 0o022


def test_login_shells_find_maven(host):
    assert host.run("bash -lc 'command -v mvn'").stdout.strip() == f"{LIB}/maven/bin/mvn"


def test_downloads_through_the_configured_mirror(host):
    # Has to download the help plugin first
    cmd = host.run(f"{MVN} help:effective-settings")
    assert cmd.succeeded, cmd.stdout + cmd.stderr
    assert "Downloaded from molecule-mirror: https://repo1.maven.org/maven2" in cmd.stdout
    assert "<id>molecule-mirror</id>" in cmd.stdout
    assert "<id>maven-default-http-blocker</id>" in cmd.stdout
