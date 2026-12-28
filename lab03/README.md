# Lab 03: Network segmentation with nftables

Company site split into three networks (employees, servers and guests) behind a Linux firewall. Traffic between networks is **denied by default**, and only what the policy requires is allowed.

## Topology

```
 empleado ---- eth1 +------+ eth2 ---- servidor
 10.1.10.10         |      |           10.1.20.10
                    |  fw  |
 invitado ---- eth3 |      | eth4 ---- internet
 10.1.30.10         +------+           203.0.113.10
```

| Network | Firewall interface | Subnet | Firewall IP | Host |
|---|---|---|---|---|
| Employees | eth1 | 10.1.10.0/24 | 10.1.10.1 | `empleado` (10.1.10.10) |
| Servers | eth2 | 10.1.20.0/24 | 10.1.20.1 | `servidor` (10.1.20.10, nginx) |
| Guests | eth3 | 10.1.30.0/24 | 10.1.30.1 | `invitado` (10.1.30.10) |
| Simulated Internet | eth4 | 203.0.113.0/24 | 203.0.113.1 | `internet` (203.0.113.10) |

The `eth0` interface on each node belongs to the Containerlab management network and is not part of the design.

## Security policy

| From / To | Employees | Servers | Internet | Firewall itself |
|---|---|---|---|---|
| **Employees** | - | Web only (TCP 80) | Allowed | Allowed |
| **Guests** | Denied | Denied | Allowed | Denied |
| **Servers** | Denied | - | Denied | Allowed |

## Firewall rules

From `firewall.nft`:

```
chain forward {
  type filter hook forward priority 0; policy drop;

  ct state established,related accept

  iifname "eth1" oifname "eth2" tcp dport 80 accept
  iifname "eth1" oifname "eth4" accept
  iifname "eth3" oifname "eth4" accept
}

chain input {
  type filter hook input priority 0; policy accept;

  iifname "eth3" drop
}

chain postrouting {
  type nat hook postrouting priority 100;
  oifname "eth4" masquerade
}
```

| Chain | Applies to |
|---|---|
| `forward` | Traffic crossing the firewall from one network to another |
| `input` | Traffic addressed to the firewall itself |
| `postrouting` | Source NAT for traffic leaving towards the Internet |

## Design decisions

- **Deny by default between networks:** a new service is not reachable until it is explicitly allowed.
- **Stateful filtering:** replies to allowed connections are accepted, but servers cannot start connections to employees. A compromised server cannot be used to reach the employee network directly.
- **Only TCP 80 towards the server:** employees can use the web service, but nothing else on that machine.
- **NAT on the Internet interface:** private addresses are hidden behind the firewall address.

## Usage

Deploy the lab from the `lab03` folder. The firewall node installs nftables at startup, so Internet access is required.

```bash
sudo containerlab deploy -t lab03.clab.yml
```

Reload the rules after changing them:

```bash
docker exec clab-lab03-fw nft -f /firewall.nft
```

Show the active rules:

```bash
docker exec clab-lab03-fw nft list ruleset
```

The output also includes an `ip nat` table created by Docker for its internal DNS. It is not part of this lab.

Destroy the lab:

```bash
sudo containerlab destroy -t lab03.clab.yml --cleanup
```

## Test results

| Test | Command | Expected | Result |
|---|---|---|---|
| Employee to web server | `docker exec clab-lab03-empleado wget -qO- -T 3 http://10.1.20.10` | Allowed | nginx page received |
| Employee to Internet | `docker exec clab-lab03-empleado ping -c 2 203.0.113.10` | Allowed | 0% packet loss |
| Guest to Internet | `docker exec clab-lab03-invitado ping -c 2 203.0.113.10` | Allowed | 0% packet loss |
| Guest to web server | `docker exec clab-lab03-invitado wget -qO- -T 3 http://10.1.20.10` | Denied | Timed out |
| Guest to employee | `docker exec clab-lab03-invitado ping -c 2 10.1.10.10` | Denied | 100% packet loss |
| Employee ping to server | `docker exec clab-lab03-empleado ping -c 2 10.1.20.10` | Denied | 100% packet loss |
| Server to employee | `docker exec clab-lab03-servidor ping -c 2 10.1.10.10` | Denied | 100% packet loss |
| Guest to firewall | `docker exec clab-lab03-invitado ping -c 2 10.1.10.1` | Denied | 100% packet loss |

## Troubleshooting

### Guests could reach the firewall itself

- **Symptom:** guests were blocked from the internal networks, but could still ping the firewall at `10.1.10.1`.
- **Cause:** traffic addressed to the firewall does not go through the `forward` chain. It goes through `input`, which had no rules.
- **Fix:** add an `input` chain that drops everything coming from the guest interface.

### Telling a blocked service from a broken one

- **Symptom:** `wget` from the guest network ends with `download timed out`.
- **Diagnosis:** a timeout alone does not prove that the firewall is responsible, since the server could be down. The same request from the employee network works, which confirms that the server is up and the firewall is blocking the guest.


