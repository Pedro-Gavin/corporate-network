# Tools
apk add --no-cache iproute2 tcpdump

# Create the switch with VLAN support
ip link add br0 type bridge vlan_filtering 1 vlan_default_pvid 0
ip link set eth1 master br0
ip link set eth2 master br0
ip link set eth3 master br0
ip link set eth4 master br0
ip link set br0 up

# Access ports: one VLAN, for computers
bridge vlan add dev eth1 vid 10 pvid untagged
bridge vlan add dev eth2 vid 20 pvid untagged

# Trunk ports: both VLANs, tagged
bridge vlan add dev eth3 vid 10
bridge vlan add dev eth3 vid 20
bridge vlan add dev eth4 vid 10
bridge vlan add dev eth4 vid 20
