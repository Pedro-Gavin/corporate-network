apk add --no-cache iproute2

# One virtual interface per VLAN on the same cable
ip link add link eth1 name eth1.10 type vlan id 10
ip link add link eth1 name eth1.20 type vlan id 20
ip link set eth1.10 up
ip link set eth1.20 up

# Gateway of each VLAN
ip addr add 10.7.10.1/24 dev eth1.10
ip addr add 10.7.20.1/24 dev eth1.20
