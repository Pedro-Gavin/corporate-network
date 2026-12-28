# Lab 07: VLANs and inter-VLAN routing

Two departments, sales and administration, spread across two switches. Each department has its own **VLAN**, a single **802.1Q trunk** connects the switches, and a router connects both VLANs through one cable (*router-on-a-stick*).

## Topology

```
 ventas1 - eth1 +                         + eth1 - ventas2
  (VLAN 10)     +- sw1 - eth3 === eth3 - sw2        (VLAN 10)
 admin1  - eth2 +   |      trunk          + eth2 - admin2
  (VLAN 20)       eth4                              (VLAN 20)
                    | trunk
                  eth1
                   r1
```

### VLANs

| VLAN | Department | Subnet | Gateway |
|---|---|---|---|
| 10 | Sales (`ventas`) | 10.7.10.0/24 | 10.7.10.1 |
| 20 | Administration (`admin`) | 10.7.20.0/24 | 10.7.20.1 |

### Switch ports

| Switch | Port | Type | VLAN | Connected to |
|---|---|---|---|---|
| sw1 | eth1 | Access | 10 | ventas1 (10.7.10.11) |
| sw1 | eth2 | Access | 20 | admin1 (10.7.20.11) |
| sw1 | eth3 | Trunk | 10, 20 | sw2 |
| sw1 | eth4 | Trunk | 10, 20 | r1 |
| sw2 | eth1 | Access | 10 | ventas2 (10.7.10.12) |
| sw2 | eth2 | Access | 20 | admin2 (10.7.20.12) |
| sw2 | eth3 | Trunk | 10, 20 | sw1 |

The `eth0` interface on each node belongs to the Containerlab management network and is not part of the design.

## Files

| File | Purpose |
|---|---|
| `lab07.clab.yml` | Nodes, links and PC configuration |
| `sw1.sh`, `sw2.sh` | Switches: Linux bridges with VLAN filtering, access and trunk ports |
| `r1.sh` | Router: one subinterface per VLAN |

## Design decisions

- **One VLAN per department:** computers are grouped by function, regardless of the switch they are connected to.
- **A trunk between switches:** one cable carries all VLANs, instead of one cable per VLAN.
- **No default VLAN:** the bridges are created with `vlan_default_pvid 0`, so a port carries no traffic until it is assigned to a VLAN.
- **Router-on-a-stick:** traffic between departments must go through the router, which is the point where it can be controlled.

## Usage

The host needs the `8021q` kernel module. The switches and the router install their tools at startup, so Internet access is required.

```bash
sudo modprobe 8021q
sudo containerlab deploy -t lab07.clab.yml
```

Show the VLANs of a switch:

```bash
docker exec clab-lab07-sw1 bridge vlan show
```

Destroy the lab:

```bash
sudo containerlab destroy -t lab07.clab.yml --cleanup
```

## Test results

| Test | Router | Result |
|---|---|---|
| `ventas1` to `ventas2` (same VLAN, different switch) | Not configured | 0% packet loss |
| `admin1` to `admin2` (same VLAN, different switch) | Not configured | 0% packet loss |
| `ventas1` to `admin1` (different VLAN, same switch) | Not configured | 100% packet loss |
| `ventas1` to `admin1` (different VLAN, same switch) | Configured | 0% packet loss |

With the router configured, traffic between VLANs goes through it, even when both computers are connected to the same switch:

```
$ docker exec clab-lab07-ventas1 traceroute -n 10.7.20.12
 1  10.7.10.1  0.005 ms  0.003 ms  0.003 ms
 2  10.7.20.12  0.004 ms  0.004 ms  0.004 ms
```

### VLAN tags on the trunk

A capture on the trunk shows the 802.1Q tag that tells the other switch which VLAN each frame belongs to:

```
$ docker exec -d clab-lab07-ventas1 ping -c 5 10.7.10.12
$ docker exec clab-lab07-sw1 tcpdump -e -n -c 4 -i eth3 vlan
ethertype 802.1Q (0x8100), length 102: vlan 10, p 0, ethertype IPv4 (0x0800), 10.7.10.11 > 10.7.10.12: ICMP echo request
ethertype 802.1Q (0x8100), length 102: vlan 10, p 0, ethertype IPv4 (0x0800), 10.7.10.12 > 10.7.10.11: ICMP echo reply
```

Output shortened: timestamps and MAC addresses removed.

### Isolation does not depend on the IP address

Giving `admin1` an address from the sales subnet does not give it access to that network, because the switch keeps its port in VLAN 20:

```
$ docker exec clab-lab07-admin1 ip addr add 10.7.10.99/24 dev eth1
$ docker exec clab-lab07-ventas1 ping -c 2 10.7.10.99
2 packets transmitted, 0 packets received, 100% packet loss
$ docker exec clab-lab07-admin1 ip addr del 10.7.10.99/24 dev eth1
```


