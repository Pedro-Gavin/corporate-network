# Lab 04: DHCP and DNS with dnsmasq

Office network where the computers get their IP address automatically through **DHCP** and find each other by name through **DNS**. Both services run on a single [dnsmasq](https://dnsmasq.org) server.

## Topology

```
 dns  10.4.0.2   ---- eth1 +------+ eth3 ---- pc1  (DHCP)
                           |  sw  |
 web  10.4.0.10  ---- eth2 +------+ eth4 ---- pc2  (DHCP)
```

All nodes share the network `10.4.0.0/24`.

| Node | Role | IP address |
|---|---|---|
| sw | Switch (Linux bridge) | - |
| dns | DHCP and DNS server | 10.4.0.2 (static) |
| web | Web server (nginx) | 10.4.0.10 (static) |
| pc1, pc2 | Clients | Assigned by DHCP (10.4.0.100 - 10.4.0.150) |

The `eth0` interface on each node belongs to the Containerlab management network and is not part of the design.

### DNS names

| Name | Resolves to | Origin |
|---|---|---|
| `web.empresa.lan` | 10.4.0.10 | Defined in `dnsmasq.conf` |
| `intranet.empresa.lan` | 10.4.0.10 | Defined in `dnsmasq.conf` |
| `pc1.empresa.lan`, `pc2.empresa.lan` | Address assigned by DHCP | Registered when the client gets its lease |

## Design decisions

- **Static addresses for servers, DHCP for clients:** services must always be found at the same address, while computers can change.
- **DHCP and DNS on the same server:** client names are registered automatically and stay correct when their address changes.
- **A switch instead of direct links:** a client without an IP address looks for the DHCP server using broadcast, which only reaches devices on the same network.
- **Local domain:** `local=/empresa.lan/` makes the server answer for this domain itself, without asking any other DNS server.

## Usage

Deploy the lab from the `lab04` folder. The `dns` node installs dnsmasq at startup, so Internet access is required.

```bash
sudo containerlab deploy -t lab04.clab.yml
```

Request an IP address from each client:

```bash
docker exec clab-lab04-pc1 udhcpc -i eth1 -n -q -x hostname:pc1
docker exec clab-lab04-pc2 udhcpc -i eth1 -n -q -x hostname:pc2
```

Check name resolution and access to the web server:

```bash
docker exec clab-lab04-pc1 nslookup intranet.empresa.lan
docker exec clab-lab04-pc1 wget -qO- -T 3 http://web.empresa.lan
docker exec clab-lab04-pc1 ping -c 2 pc2.empresa.lan
```

Restart the service after changing `dnsmasq.conf`:

```bash
docker exec clab-lab04-dns sh -c "pkill dnsmasq; sleep 1; dnsmasq -C /dnsmasq.conf"
```

Destroy the lab:

```bash
sudo containerlab destroy -t lab04.clab.yml --cleanup
```

## How DHCP works

The server log shows the four steps of the process (DORA):

```
$ docker exec clab-lab04-dns grep -E "DHCP(DISCOVER|OFFER|REQUEST|ACK)" /var/log/dnsmasq.log
DHCPDISCOVER(eth1) aa:c1:ab:2a:a2:9a
DHCPOFFER(eth1) 10.4.0.120 aa:c1:ab:2a:a2:9a
DHCPREQUEST(eth1) 10.4.0.120 aa:c1:ab:2a:a2:9a
DHCPACK(eth1) 10.4.0.120 aa:c1:ab:2a:a2:9a pc1
```

Output shortened: timestamps and repeated lines removed.

| Step | Meaning |
|---|---|
| Discover | The client asks if there is a DHCP server |
| Offer | The server offers an address |
| Request | The client asks for that address |
| Ack | The server confirms the lease |

## Test results

| Test | Result |
|---|---|
| `pc1` requests an address | 10.4.0.120, leased for 1 hour |
| `pc2` requests an address | 10.4.0.133, leased for 1 hour |
| `pc1` resolves `web.empresa.lan` | 10.4.0.10 |
| `pc1` resolves `intranet.empresa.lan` | 10.4.0.10 |
| `pc1` opens `http://web.empresa.lan` | nginx page received |
| `pc1` pings `pc2.empresa.lan` | 0% packet loss |

## Troubleshooting

### dnsmasq does not start again after a restart

- **Symptom:** the service worked after deploying the lab, but failed when restarted:

  ```
  dnsmasq: cannot open log /tmp/dnsmasq.log: Permission denied
  ```

  Clients got `Connection refused` when resolving names.
- **Cause:** dnsmasq creates its log file and assigns it to an unprivileged user. In shared directories such as `/tmp`, the Linux kernel can prevent even root from opening another user's file this way (`fs.protected_regular`), so the second start failed.
- **Diagnosis:** `Connection refused` means that the host is reachable but no service is listening. This pointed to the dnsmasq process and not to the network.
- **Fix:** store the log in the standard directory:

  ```
  log-facility=/var/log/dnsmasq.log
  ```

### Clients cannot update their DNS server

- **Cause:** Docker mounts `/etc/resolv.conf` inside each container, so the DHCP client cannot replace it.
- **Fix:** the topology file unmounts it on `pc1` and `pc2` at startup with `umount /etc/resolv.conf`.

