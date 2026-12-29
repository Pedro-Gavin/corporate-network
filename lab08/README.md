# Lab 08: Network monitoring with Prometheus and Grafana

The OSPF triangle from [lab 02](../lab02/), now monitored in real time. A dashboard shows the state of every router and link, and alerts are raised when something fails.

![Dashboard during a link failure](images/failover.png)

*The link between `r1` and `r2` is cut at 22:50:30. Both ends turn red and OSPF moves the traffic to the path through `r3`.*

## How it works

```
 r1, r2, r3          Prometheus               Grafana
 node_exporter  <--  collects metrics    <--  dashboard
 port 9100           every 5 seconds          port 3000
                     and evaluates alerts
                     port 9090
```

| Component | Role |
|---|---|
| node_exporter | Runs on each router and publishes the state and traffic of its interfaces |
| Prometheus | Collects and stores the metrics, and evaluates the alert rules |
| Grafana | Displays the metrics in a dashboard |

The addressing plan and the router configuration are the ones from lab 02.

## Files

| File | Purpose |
|---|---|
| `lab08.clab.yml` | Routers, PCs, Prometheus and Grafana |
| `monitor.sh` | Installs and starts node_exporter on each router |
| `prometheus.yml` | Routers to monitor and collection interval |
| `alerts.yml` | Alert rules |
| `grafana/` | Data source and dashboard, loaded automatically |

## Alerts

| Alert | Condition | Meaning |
|---|---|---|
| `LinkDown` | `node_network_up{device=~"eth[1-3]"} == 0` for 10 seconds | An interface is down |
| `RouterDown` | `up == 0` for 10 seconds | Prometheus cannot reach the router metrics |

Both are needed: a router that is completely down cannot report that its interfaces are down.

Alerts are shown in the Prometheus web interface. Sending notifications is outside the scope of this lab.

## Design decisions

- **Dashboard as code:** the data source and the dashboard are files in the repository, so the lab is ready to use after deploying it.
- **Local access only:** Grafana and Prometheus listen on `127.0.0.1`, and are reached remotely through an SSH tunnel.
- **10 seconds before alerting:** very short interruptions do not raise an alert.

## Usage

Deploy the lab from the `lab08` folder. The routers install node_exporter at startup, so Internet access is required.

```bash
sudo containerlab deploy -t lab08.clab.yml
```

If the lab runs on a remote server or a virtual machine without a graphical interface, open an SSH tunnel from your computer:

```bash
ssh -L 3000:localhost:3000 -L 9090:localhost:9090 user@server
```

| Service | Address |
|---|---|
| Grafana dashboard | http://localhost:3000 |
| Prometheus alerts | http://localhost:9090/alerts |

Reload Prometheus after changing the alert rules:

```bash
docker kill -s HUP clab-lab08-prometheus
```

Destroy the lab:

```bash
sudo containerlab destroy -t lab08.clab.yml --cleanup
```

## Failure tests

### Link failure

Generate traffic between `pc1` and `pc2`, and cut the link between `r1` and `r2`:

```bash
docker exec -d clab-lab08-pc1 ping -c 600 -s 1400 10.0.2.10
docker exec clab-lab08-r1 ip link set eth2 down
```

What the dashboard shows:

- **Two interfaces down** (`r1 eth2` and `r2 eth2`), because a cut cable is detected at both ends.
- **All routers up**, so the problem is in the link and not in a device.
- **Traffic moves** from the `eth2` interfaces to the `eth3` interfaces, while the traffic of the PCs continues.

The traffic change looks gradual because the graph shows the average of the last 30 seconds.

Restore the link:

```bash
docker exec clab-lab08-r1 ip link set eth2 up
```

### Router not responding

Stop the metrics service on `r3`:

```bash
docker exec clab-lab08-r3 pkill node_exporter
```

`RouterDown` is raised only for `r3`:

![RouterDown alert for r3](images/router-down.png)

Start it again:

```bash
docker exec clab-lab08-r3 sh /monitor.sh
```

In this test the router keeps forwarding traffic, and only its monitoring stops. Prometheus cannot tell the difference, so the first step after this alert is to check whether the device itself responds.

## Troubleshooting

### RouterDown fired for the wrong routers

- **Symptom:** after stopping `r3`, the alert was raised for `r1` and `r2`, which were working, and not for `r3`.
- **Cause:** the first version of the rule used `node_network_up == 0`, which measures interfaces instead of routers. This caused two problems:
  - It included the loopback interface (`lo`). Linux reports its state as `unknown`, so its value is always 0.
  - `r3` was not sending any data, so there was no value to compare with 0.
- **Diagnosis:** the alert labels included `device="lo"`.
- **Fix:** use the `up` metric, which Prometheus generates by itself each time it tries to contact a router:

  ```yaml
  expr: up == 0
  ```


