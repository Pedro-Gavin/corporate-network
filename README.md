# Corporate Network Lab

[![Firewall tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)

Multi-site company network simulated with [Containerlab](https://containerlab.dev) and Linux containers. Each lab is defined as code and can be deployed with a single command.

## Labs

| Lab | Topic | What it shows |
|---|---|---|
| [lab01](lab01/) | Static routing | Two sites connected with manually defined routes |
| [lab02](lab02/) | OSPF | Three sites with dynamic routing and automatic failover |
| [lab03](lab03/) | Firewall | Employee, server and guest networks isolated with nftables |
| [lab04](lab04/) | DHCP and DNS | Automatic addressing and name resolution with dnsmasq |
| [tests](tests/) | Automated testing | Firewall policy of lab 03 checked with pytest and GitHub Actions |
| [lab06](lab06/) | Automation | OSPF routers configured from a single template with Ansible |
| [lab07](lab07/) | VLANs | Departments isolated across two switches, with 802.1Q trunks and inter-VLAN routing |

Each folder contains the topology file, the configuration and a README with the addressing plan, usage and troubleshooting notes.

## Automated tests
 
The firewall policy of lab 03 is checked with [8 automated tests](tests/). GitHub Actions deploys the lab and runs them on every push.

## Tools

- **Containerlab** and **Docker** to build the topologies
- **FRRouting** as the routing software
- **Linux bridges** as switches, with VLAN filtering
- **nftables** for packet filtering and NAT
- **dnsmasq** for DHCP and DNS
- **pytest** and **GitHub Actions** for automated testing
- **Ansible** for configuration management
- **Alpine Linux** for the end hosts

## Getting started

Requires Linux with Docker and Containerlab installed.

Clone the repository and follow the README of the lab you want to run:

- [Lab 01: Static routing](lab01/)
- [Lab 02: OSPF with automatic failover](lab02/)
- [Lab 03: Network segmentation with nftables](lab03/)
- [Lab 04: DHCP and DNS with dnsmasq](lab04/)
- [Automated firewall tests](tests/)
- [Lab 06: Router configuration with Ansible](lab06/)
- [Lab 07: VLANs and inter-VLAN routing](lab07/)
