# Corporate Network Lab
 
Simulation of a two-site company network, deployed as code with [Containerlab](https://containerlab.dev) and Linux containers. The two sites are connected using **static routing**.
 
## Topology
 
```
      Site A                  Link                  Site B
   10.0.1.0/24           10.0.12.0/24            10.0.2.0/24
 
 pc1 ------------- r1 ------------------- r2 ------------- pc2
    eth1       eth1  eth2             eth1  eth2       eth1
```
 
### IP addressing
 
| Node | Interface | IP address | Connected to |
|---|---|---|---|
| pc1 | eth1 | 10.0.1.10/24 | r1 |
| r1 | eth1 | 10.0.1.1/24 | pc1 |
| r1 | eth2 | 10.0.12.1/24 | r2 |
| r2 | eth1 | 10.0.12.2/24 | r1 |
| r2 | eth2 | 10.0.2.1/24 | pc2 |
| pc2 | eth1 | 10.0.2.10/24 | r2 |
 
The `eth0` interface on each node belongs to the Containerlab management network and is not part of the design.
 
### Static routes
 
| Node | Destination network | Next hop |
|---|---|---|
| pc1 | 10.0.12.0/24 | 10.0.1.1 |
| pc1 | 10.0.2.0/24 | 10.0.1.1 |
| r1 | 10.0.2.0/24 | 10.0.12.2 |
| r2 | 10.0.1.0/24 | 10.0.12.1 |
| pc2 | 10.0.12.0/24 | 10.0.2.1 |
| pc2 | 10.0.1.0/24 | 10.0.2.1 |
 
## Requirements
 
- Linux (developed on an Ubuntu virtual machine)
- Docker
- Containerlab
 
## Usage
 
Deploy the lab from the repository folder:
 
```bash
sudo containerlab deploy -t lab01.clab.yml
```
 
IP addresses and routes are applied automatically at startup.
 
Check connectivity between sites:
 
```bash
docker exec clab-lab01-pc1 ping -c 3 10.0.2.10
docker exec clab-lab01-pc1 traceroute -n 10.0.2.10
```
 
Traffic should go through `r1` (10.0.1.1) and `r2` before reaching `pc2` (10.0.2.10).
 
Destroy the lab:
 
```bash
sudo containerlab destroy -t lab01.clab.yml --cleanup
```
 
## Troubleshooting
 
Issues found while building the lab.
 
### 1. Route rejected on pc1
 
- **Symptom:** `pc1` rejects the route to `10.0.2.0/24`.
- **Cause:** the next hop was not a directly connected neighbor. `pc1` is only connected to `r1`, so it cannot use an IP address of `r2` as its next hop.
- **Fix:** use the IP address of `r1` on the `pc1` network:
 
  ```bash
  ip route add 10.0.2.0/24 via 10.0.1.1
  ```
 
### 2. Route to a single host instead of the network
 
- **Symptom:** the route only works for one IP address, not for the whole network.
- **Cause:** when `10.0.12.2` is written without a mask, Linux creates a `/32` route.
- **Fix:** specify the network and its mask, `10.0.12.0/24`.
 
### 3. IP addresses on the wrong interfaces
 
- **Symptom:** `r2` cannot reach its neighbors, even though the links are defined correctly.
- **Cause:** the `eth1` and `eth2` addresses were swapped on `r2`.
- **Diagnosis:** compare the output of `ip addr` with the `links` section of the topology file.
- **Fix:** assign `10.0.12.2/24` to `eth1` and `10.0.2.1/24` to `eth2`.
