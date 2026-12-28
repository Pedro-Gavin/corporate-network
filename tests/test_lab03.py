import subprocess

import pytest

LAB = "clab-lab03"
NODES = ["fw", "empleado", "servidor", "invitado", "internet"]

EMPLOYEE = "10.1.10.10"
SERVER = "10.1.20.10"
FIREWALL = "10.1.10.1"
INTERNET = "203.0.113.10"


def run(node, command):
    """Run a command inside a node. Return True if it succeeds."""
    assert node in NODES, f"Unknown node: {node}"
    result = subprocess.run(
        ["docker", "exec", f"{LAB}-{node}", *command.split()],
        capture_output=True,
        timeout=20,
    )
    return result.returncode == 0


def can_ping(node, ip):
    return run(node, f"ping -c 2 -W 1 {ip}")


def can_open_web(node, ip):
    return run(node, f"wget -qO- -T 3 http://{ip}")


@pytest.fixture(scope="session", autouse=True)
def lab_is_running():
    """Stop if the lab is down: blocked traffic tests would pass by mistake."""
    for node in NODES:
        if not run(node, "true"):
            pytest.exit(f"{LAB}-{node} is not running. Deploy lab03 first.", returncode=1)


# Allowed traffic

def test_employee_can_open_web_server():
    assert can_open_web("empleado", SERVER)


def test_guest_can_reach_internet():
    assert can_ping("invitado", INTERNET)

def test_employee_can_reach_internet():
    assert can_ping("empleado", INTERNET)
# Blocked traffic

def test_guest_cannot_open_web_server():
    assert not can_open_web("invitado", SERVER)

def test_guest_cannot_reach_employee():
    assert not can_ping("invitado", EMPLOYEE)

def test_employee_cannot_ping_server():
    assert not can_ping("empleado", SERVER)

def test_server_cannot_reach_employee():
    assert not can_ping("servidor", EMPLOYEE)

def test_guest_cannot_reach_firewall():
    assert not can_ping("invitado", FIREWALL)
