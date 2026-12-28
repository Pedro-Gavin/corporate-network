# Lab 06: Router configuration with Ansible

The OSPF triangle from [lab 02](../lab02/), now configured with [Ansible](https://docs.ansible.com). The routers start without any configuration. A single template and an inventory generate the configuration of each router, apply it and check the result.

## Topology

```
                      pc1
                       |
                       | eth1
                      r1
                eth2 /  \ eth3
                    /    \
      10.0.12.0/24 /      \ 10.0.13.0/24
                  /        \
            eth2 /          \ eth2
    pc2 ------ r2 ---------- r3 ------ pc3
          eth1   eth3    eth3   eth1
                10.0.23.0/24
```

The addressing plan is the same as in lab 02 and is defined in `inventory.yml`.

## How it works

```
inventory.yml          templates/frr.conf.j2
(data per router)  +   (common structure)      ->  frr.conf for r1, r2 and r3
```

| File | Purpose |
|---|---|
| `inventory.yml` | Routers and their data: router ID, interfaces, addresses and optional OSPF cost |
| `templates/frr.conf.j2` | Jinja2 template of the FRRouting configuration |
| `playbook.yml` | Generates the configuration, reloads FRR if it changed and checks the OSPF neighbors |
| `lab06.clab.yml` | Nodes, links and PC configuration |
| `daemons` | FRRouting daemons to start |

## Design decisions

- **One template for all routers:** the structure is written once, and only the data changes between routers.
- **Reload only when needed:** FRR is reloaded by a handler, which runs only on routers whose configuration has changed.
- **Verification included:** the playbook does not finish successfully until every router has two OSPF neighbors in `Full` state.

## Usage

From the root of the repository, create a virtual environment and install Ansible:

```bash
python3 -m venv .venv
source .venv/bin/activate
cd lab06
pip install -r requirements.txt
```

Deploy the lab and configure the routers:

```bash
sudo containerlab deploy -t lab06.clab.yml
ansible-playbook -i inventory.yml playbook.yml
```

The last task may show several `FAILED - RETRYING` messages while OSPF converges. This is expected.

Destroy the lab:

```bash
sudo containerlab destroy -t lab06.clab.yml --cleanup
```

## Idempotence

Running the playbook a second time makes no changes, because the routers are already in the desired state:

| Router | First run | Second run |
|---|---|---|
| r1 | changed=2 | changed=0 |
| r2 | changed=2 | changed=0 |
| r3 | changed=2 | changed=0 |

## Use case: moving traffic away from a link

Before working on the link between `r1` and `r2`, traffic can be moved to the path through `r3` by raising the OSPF cost of the direct link.

**1. Normal operation:** direct path.

```
$ docker exec clab-lab06-pc1 traceroute -n 10.0.2.10
 1  10.0.1.1  0.016 ms  0.007 ms  0.004 ms
 2  10.0.12.2  0.004 ms  0.003 ms  0.004 ms
 3  10.0.2.10  0.003 ms  0.004 ms  0.004 ms
```

**2. Change:** add `cost: 100` to `eth2` on `r1` and `r2` in `inventory.yml`. Both ends are needed because each router calculates its own path.

```yaml
- { name: eth2, ip: 10.0.12.1/24, cost: 100 }
```

**3. Apply:** the `--diff` option shows the exact lines that change.

```
$ ansible-playbook -i inventory.yml playbook.yml --diff
...
 interface eth2
  ip address 10.0.12.1/24
  ip ospf area 0
+ ip ospf cost 100
...
r1 : ok=3    changed=2
r2 : ok=3    changed=2
r3 : ok=2    changed=0
```

`r3` was not modified, since its configuration did not change.

**4. Result:** traffic goes through `r3`.

```
$ docker exec clab-lab06-pc1 traceroute -n 10.0.2.10
 1  10.0.1.1  0.031 ms  0.005 ms  0.004 ms
 2  10.0.13.3  0.005 ms  0.004 ms  0.004 ms
 3  10.0.23.2  0.004 ms  0.005 ms  0.003 ms
 4  10.0.2.10  0.003 ms  0.004 ms  0.003 ms
```

The direct path now costs 110, and the path through `r3` costs 30.

To return to normal operation, remove `cost: 100` from both routers and run the playbook again.

### Observed limitation

After applying the change, the neighbor check needed about 35 seconds to pass on `r1` and `r3`, which indicates that OSPF neighbors were re-established during the reload. In a production network, this change should be made in a maintenance window.


