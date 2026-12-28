# Automated firewall tests

Tests that check the security policy of [lab 03](../lab03/) with [pytest](https://pytest.org). They run commands inside the lab containers and verify both what must work and **what must be blocked**.

GitHub Actions deploys the lab and runs these tests on every push to `main` and on every pull request.

## What is tested

| Test | From | To | Expected |
|---|---|---|---|
| `test_employee_can_open_web_server` | Employee | Web server (TCP 80) | Allowed |
| `test_guest_can_reach_internet` | Guest | Internet | Allowed |
| `test_employee_can_reach_internet` | Employee | Internet | Allowed |
| `test_guest_cannot_open_web_server` | Guest | Web server (TCP 80) | Denied |
| `test_guest_cannot_reach_employee` | Guest | Employee | Denied |
| `test_employee_cannot_ping_server` | Employee | Server (ping) | Denied |
| `test_server_cannot_reach_employee` | Server | Employee | Denied |
| `test_guest_cannot_reach_firewall` | Guest | Firewall | Denied |

## Usage

Deploy the lab from the `lab03` folder:

```bash
sudo containerlab deploy -t lab03.clab.yml
```

From the root of the repository, create a virtual environment and run the tests:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v tests
```

## Checking that the tests detect problems

A test that has never failed proves very little. To verify them, this rule was added to the firewall on purpose, giving guests access to the servers:

```
iifname "eth3" oifname "eth2" accept
```

Only the affected test failed:

```
test_guest_can_reach_internet PASSED
test_guest_cannot_open_web_server FAILED
test_guest_cannot_reach_employee PASSED
...
E       AssertionError: assert not True
E        +  where True = can_open_web('invitado', '10.1.20.10')
```

After removing the rule, the 8 tests passed again.

## Avoiding false positives

Tests for blocked traffic have a risk: they pass whenever the connection fails, **for any reason**. Two checks prevent this:

- **The lab must be running.** If any container is down, the run stops instead of reporting the traffic as blocked.
- **Node names must exist.** During development, a test used `employee` instead of `empleado`. The container did not exist, the command failed and the test passed without checking the firewall. Unknown names now make the test fail.
