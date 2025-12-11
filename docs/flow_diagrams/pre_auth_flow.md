# Pre-Authentication Scanning Flow

```
Start
  │
  ├─ Enable monitor mode (wlan0mon)
  │
  ├─ Start packet capture (Scapy)
  │
  ├─ For each 802.11 Beacon/Probe Response:
  │     ├─ Extract SSID/BSSID
  │     ├─ Derive channel (DS Param IE → RadioTap freq fallback)
  │     ├─ Extract RSSI (RadioTap dBm_AntSignal)
  │     ├─ Detect security (Privacy bit, RSN IE, WPA IE)
  │     ├─ Assign risk (Open/WEP=High, WPA=Medium, RSN/WPA3=Low)
  │     ├─ Update channel stats (networks per channel, avg RSSI)
  │     └─ Append record to NDJSON buffer
  │
  ├─ Flush NDJSON buffer to disk (wifi_scan.ndjson)
  │
  ├─ (Optional) Save packets to PCAP
  │
  └─ On exit:
        ├─ Flush remaining data
        ├─ Save PCAP if requested
        └─ Print channel performance summary
```
