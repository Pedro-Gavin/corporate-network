# Lab 02: OSPF with automatic failover

Three company sites connected in a triangle. The routers run [FRRouting](https://frrouting.org) and learn their routes through **OSPF**, so traffic is rerouted automatically when a link goes down.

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

### IP addressing

| Node | Interface | IP address | Connected to |
|---|---|---|---|
| r1 | eth1 | 10.0.1.1/24 | pc1 |
| r1 | eth2 | 10.0.12.1/24 | r2 |
| r1 | eth3 | 10.0.13.1/24 | r3 |
| r2 | eth1 | 10.0.2.1/24 | pc2 |
| r2 | eth2 | 10.0.12.2/24 | r1 |
| r2 | eth3 | 10.0.23.2/24 | r3 |
| r3 | eth1 | 10.0.3.1/24 | pc3 |
| r3 | eth2 | 10.0.13.3/24 | r1 |
| r3 | eth3 | 10.0.23.3/24 | r2 |
| pc1 | eth1 | 10.0.1.10/24 | r1 |
| pc2 | eth1 | 10.0.2.10/24 | r2 |
| pc3 | eth1 | 10.0.3.10/24 | r3 |

The `eth0` interface on each node belongs to the Containerlab management network and is not part of the design.

## Design decisions

- **OSPF instead of static routes:** routers discover the networks by themselves and recalculate the path after a failure.
- **Triangle topology:** every site has two paths to the others, so a single link failure between routers does not isolate any site.
- **Single area (area 0):** enough for a network of three routers.
- **Passive interfaces towards the PCs:** the LANs are advertised, but no OSPF neighbors are accepted from them.

## Files

| File | Purpose |
|---|---|
| `lab02.clab.yml` | Nodes, links and PC configuration |
| `daemons` | FRRouting daemons to start, shared by the three routers |
| `r1/frr.conf`, `r2/frr.conf`, `r3/frr.conf` | Interfaces and OSPF configuration of each router |

## Usage

Deploy the lab from the `lab02` folder:

```bash
sudo containerlab deploy -t lab02.clab.yml
```

Wait about one minute for OSPF to converge, then check the neighbors and the learned routes:

```bash
docker exec clab-lab02-r1 vtysh -c "show ip ospf neighbor"
docker exec clab-lab02-r1 vtysh -c "show ip route ospf"
```

`r1` should have two neighbors in `Full` state.

Destroy the lab:

```bash
sudo containerlab destroy -t lab02.clab.yml --cleanup
```

## Failover test

Traffic from `pc1` to `pc2` while the link between `r1` and `r2` is cut and restored.

**1. Normal operation:** direct path through `r2`.

```
$ docker exec clab-lab02-pc1 traceroute -n 10.0.2.10
 1  10.0.1.1  0.005 ms  0.003 ms  0.004 ms
 2  10.0.12.2  0.004 ms  0.004 ms  0.003 ms
 3  10.0.2.10  0.004 ms  0.003 ms  0.004 ms
```

**2. Link down:** traffic is rerouted through `r3`.

```
$ docker exec clab-lab02-r1 ip link set eth2 down
$ docker exec clab-lab02-pc1 traceroute -n 10.0.2.10
 1  10.0.1.1  0.006 ms  0.146 ms  0.003 ms
 2  10.0.13.3  0.003 ms  0.003 ms  0.004 ms
 3  10.0.23.2  0.003 ms  0.004 ms  0.004 ms
 4  10.0.2.10  0.004 ms  0.003 ms  0.004 ms
```

**3. Link restored:** traffic returns to the direct path.

```
$ docker exec clab-lab02-r1 ip link set eth2 up
$ docker exec clab-lab02-pc1 traceroute -n 10.0.2.10
 1  10.0.1.1  0.006 ms  0.003 ms  0.004 ms
 2  10.0.12.2  0.003 ms  0.003 ms  0.003 ms
 3  10.0.2.10  0.003 ms  0.003 ms  0.003 ms
```

OSPF chooses the path with the lowest total cost. Each interface has a cost of 10, so the direct path costs 20 and the path through `r3` costs 30. The longer path is only used when the direct one is not available.

## Troubleshooting

### Neighbors in 2-Way state after deployment

- **Symptom:** right after deploying the lab, `show ip ospf neighbor` shows the neighbors as `2-Way/DROther`, and `r1` only has routes to its own networks.
- **Cause:** on broadcast networks, OSPF waits about 40 seconds before electing the designated router (DR) and its backup (BDR). Routes are not exchanged until then.
- **Diagnosis:** the `Up Time` column showed that the neighbors had been up for only 8 seconds.
- **Fix:** none needed. After the election, the neighbors move to `Full` state and the routes appear.


