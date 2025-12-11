# Post-Authentication Scanning Flow

```
Start
  │
  ├─ Show legal warning (require explicit consent)
  │
  ├─ Connect to target SSID via nmcli (managed mode interface)
  │     ├─ Obtain IP via DHCP
  │     ├─ Record gateway, DNS, MAC
  │     └─ Derive network CIDR
  │
  ├─ ARP sweep for device discovery
  │     ├─ Collect IP, MAC, vendor, hostname
  │     └─ (If --active) scan common ports per host
  │
  ├─ Gateway analysis
  │     ├─ ICMP reachability
  │     ├─ Check admin ports (80/443/8080/8443/22/23/21)
  │     └─ Flag HTTP-only management
  │
  ├─ Vulnerability checks
  │     ├─ Insecure services (Telnet/FTP/etc.)
  │     ├─ HTTP admin on gateway
  │     └─ Aggregate findings
  │
  ├─ DNS checks (tcp/53 reachability)
  │
  ├─ Generate recommendations
  │
  └─ Save JSON results (post_auth_scan.json) and print summary
```
