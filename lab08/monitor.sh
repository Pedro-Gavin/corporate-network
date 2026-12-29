# Publish network metrics of this router on port 9100
apk add --no-cache prometheus-node-exporter
node_exporter --collector.disable-defaults --collector.netclass --collector.netdev >/dev/null 2>&1 &
