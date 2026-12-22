"""Functional tests for the java role."""
import os

import pytest

JVM = "/opt/epics-tools/lib/jvm"
PACKAGE = os.environ["INSTALL_METHOD"] == "package"
VERSIONS = ["25"] if PACKAGE else ["21", "25"]

archive_only = pytest.mark.skipif(PACKAGE, reason="archive method only")
package_only = pytest.mark.skipif(not PACKAGE, reason="package method only")


@pytest.mark.parametrize("version", VERSIONS)
def test_jdk_compiles_and_runs(host, version):
    home = f"{JVM}/jdk-{version}"
    cmd = host.run(
        "cd $(mktemp -d) && echo 'class T { public static void main(String[] a)"
        " { System.out.println(Runtime.version().feature()); } }' > T.java"
        f" && {home}/bin/javac T.java && {home}/bin/java -cp . T"
    )
    assert cmd.succeeded, cmd.stderr
    assert cmd.stdout.strip() == version


@pytest.mark.parametrize("version", VERSIONS)
def test_jdk_is_owned_by_root(host, version):
    java = host.file(host.file(f"{JVM}/jdk-{version}/bin/java").linked_to)
    assert (java.user, java.group) == ("root", "root")
    assert not java.mode & 0o022


def test_login_shells_use_the_selected_jdk(host):
    cmd = host.run("bash -lc 'echo $JAVA_HOME; command -v javac'")
    assert cmd.stdout.split() == [f"{JVM}/jdk-25", f"{JVM}/jdk-25/bin/javac"]


@archive_only
def test_update_replaced_the_older_release(host):
    # prepare.yml installed 25.0.3
    target = host.file(f"{JVM}/jdk-25").linked_to
    assert target != f"{JVM}/temurin-25.0.3+9"
    assert host.file(f"{JVM}/temurin-25.0.3+9").exists


@archive_only
def test_no_archives_left_behind(host):
    assert not [f for f in host.file(JVM).listdir() if f.endswith(".gz")]


@archive_only
@pytest.mark.parametrize("version", VERSIONS)
def test_ca_certificate_is_trusted(host, version):
    cmd = host.run(
        f"{JVM}/jdk-{version}/bin/keytool -list -cacerts"
        " -storepass changeit -alias molecule-test-ca"
    )
    assert cmd.succeeded, cmd.stdout
    assert "trustedCertEntry" in cmd.stdout


@package_only
def test_jdk_is_the_packaged_one(host):
    assert host.file(f"{JVM}/jdk-25").linked_to.startswith("/usr/lib/jvm/")
