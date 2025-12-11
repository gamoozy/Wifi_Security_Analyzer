# WiFi Security Analyzer 🛡️

**A Comprehensive Educational WiFi Security Assessment Tool**

Prepared by **Group D**
- Ali Aboelela (221004293)
- Amer Ashoush (221006722)
- Karim Elmasry (221005999)
- Omar Hamdy (221006553)

**Instructors:**
- Dr. Mahmoud Alnaqa
- Dr. Hesham El-Badawy

---

## ⚠️ Legal Disclaimer

**THIS TOOL IS FOR EDUCATIONAL PURPOSES ONLY.**

This WiFi Security Analyzer is designed as an educational tool for learning about network security, wireless protocols, and security assessment methodologies. 

**IMPORTANT:**
- Only use this tool on networks you **OWN** or have **EXPLICIT WRITTEN PERMISSION** to test
- Unauthorized network scanning, penetration testing, or security assessment is **ILLEGAL** in most jurisdictions
- The authors and contributors assume **NO RESPONSIBILITY** for misuse of this tool
- Users are solely responsible for ensuring their use complies with all applicable laws and regulations

By using this tool, you acknowledge that you understand and agree to these terms.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [System Requirements](#system-requirements)
- [Installation](#installation)
- [Hardware Setup](#hardware-setup)
- [Usage Guide](#usage-guide)
- [Project Architecture](#project-architecture)
- [Output Files](#output-files)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [References](#references)

---

## 🎯 Overview

The WiFi Security Analyzer is a lightweight, script-based security assessment tool designed specifically for educational environments and small laboratories. Unlike expensive commercial solutions or complex penetration testing frameworks, this tool provides:

- **Simplicity**: Easy to understand Python scripts
- **Transparency**: Open-source code for learning
- **Affordability**: Uses low-cost hardware (Alfa adapters)
- **Comprehensiveness**: Pre-auth and post-auth scanning
- **Rich Reporting**: HTML/PDF reports with visualizations

### Problem Statement

Most WiFi analysis tools are either:
- **Expensive**: Enterprise solutions cost thousands of dollars
- **Closed Source**: No visibility into how they work
- **Overly Complex**: Steep learning curve, fragmented UX
- **Limited Scope**: Either RF planning OR security, rarely both

### Our Solution

A reproducible, low-cost, script-based analyzer that:
1. Performs passive pre-authentication scanning
2. Authenticates with known credentials
3. Conducts post-authentication security checks
4. Generates comprehensive, educational reports

---

## ✨ Features

### Pre-Authentication Scanning
- **Passive Monitoring**: Capture beacon frames and probe responses
- **Network Discovery**: Detect all WiFi networks in range
- **Security Analysis**: Identify encryption types (Open, WEP, WPA, WPA2, WPA3)
- **Risk Scoring**: Automatic risk assessment (High/Medium/Low)
- **Channel Analysis**: Identify congestion and interference
- **Signal Strength**: RSSI measurement and tracking
- **PCAP Export**: Save captures for Wireshark analysis

### Post-Authentication Scanning
- **Automatic Connection**: Connect to target network
- **Device Discovery**: ARP-based host enumeration
- **Network Mapping**: Identify all connected devices
- **Port Scanning**: Detect open ports and services (optional)
- **Gateway Analysis**: Router security assessment
- **Vulnerability Detection**: Common security issues
- **DNS Analysis**: DNS server validation

### Reporting & Visualization
- **HTML Reports**: Interactive, web-based reports
- **PDF Reports**: Professional, printable documents
- **Charts & Graphs**: Risk distribution, channel congestion, security types
- **Real-time Dashboard**: Live monitoring with Rich terminal UI
- **NDJSON Export**: Structured data for further analysis

---

## 💻 System Requirements

### Operating System
- **Recommended**: Kali Linux 2023.x or newer
- **Supported**: Ubuntu 20.04+, Debian 11+, Arch Linux
- **Architecture**: x86_64, ARM64

### Software Dependencies
- **Python**: 3.8 or higher
- **Root Access**: Required for packet capture and network operations
- **Network Tools**: `iw`, `ip`, `nmcli` (NetworkManager)

### Hardware Requirements
- **Minimum**: 2GB RAM, 1 GB free disk space
- **Recommended**: 4GB RAM, 5 GB free disk space
- **Wireless Adapter**: Monitor mode capable
  - **Scanner**: Alfa AWUS1900 (recommended)
  - **Alternative**: Alfa AWUS036H, any adapter supporting monitor mode

---

## 📦 Installation

### 1. Clone the Repository

```bash
cd /opt
sudo git clone https://github.com/your-org/wifi-security-analyzer.git
cd wifi-security-analyzer
```

### 2. Install Python Dependencies

```bash
# Create virtual environment (optional but recommended)
python3 -m venv wifi-env
source wifi-env/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Install System Packages (Kali Linux)

```bash
sudo apt update
sudo apt install -y \
    wireless-tools \
    net-tools \
    network-manager \
    aircrack-ng \
    iw \
    python3-pip \
    python3-dev \
    libpcap-dev
```

### 4. Verify Installation

```bash
# Check Python version
python3 --version

# Check if Scapy can be imported
python3 -c "from scapy.all import *; print('Scapy OK')"

# List wireless interfaces
iw dev
```

---

## 🔧 Hardware Setup

### Scanner Setup (Alfa AWUS1900)

1. **Connect the Adapter**
   ```bash
   # Verify adapter is recognized
   lsusb | grep -i alfa
   # Should show: "Realtek Semiconductor Corp."
   ```

2. **Enable Monitor Mode**
   ```bash
   # Stop NetworkManager interference
   sudo systemctl stop NetworkManager
   
   # Identify interface name (e.g., wlan0)
   iw dev
   
   # Kill interfering processes
   sudo airmon-ng check kill
   
   # Enable monitor mode
   sudo airmon-ng start wlan0
   
   # Verify monitor interface (usually wlan0mon)
   iw dev
   ```

3. **Test Packet Capture**
   ```bash
   # Quick test
   sudo timeout 10 tcpdump -i wlan0mon -c 10
   ```

### Access Point Setup (Alfa AWUS036H - Optional)

If setting up a test AP:

```bash
# Install hostapd
sudo apt install hostapd

# Configure test AP (see docs/test-ap-setup.md)
# This is optional and only for controlled testing
```

---

## 🚀 Usage Guide

### Quick Start

**Basic scan (pre-authentication only):**
```bash
sudo python3 wifi_analyzer.py --interface wlan0mon
```

### Complete Workflow Examples

#### Example 1: Pre-Auth Scan with Dashboard
```bash
# 60-second passive scan with live dashboard
sudo python3 wifi_analyzer.py \
    --interface wlan0mon \
    --scan-time 60 \
    --dashboard
```

#### Example 2: Full Assessment with Reports
```bash
# Complete scan with post-auth and report generation
sudo python3 wifi_analyzer.py \
    --interface wlan0mon \
    --scan-time 120 \
    --post-auth \
    --ssid "MyTestNetwork" \
    --password "MyPassword123" \
    --report
```

#### Example 3: Active Scanning (Advanced)
```bash
# Full scan with active port scanning
sudo python3 wifi_analyzer.py \
    --interface wlan0mon \
    --post-auth \
    --ssid "TestLab" \
    --password "lab123" \
    --active \
    --report \
    --pcap
```

### Individual Script Usage

#### 1. Pre-Authentication Scanner
```bash
# Passive scan only
sudo python3 wifi_sniffer.py \
    --iface wlan0mon \
    --out scan_results.ndjson \
    --pcap capture.pcap
```

#### 2. Post-Authentication Scanner
```bash
# Connect and scan
sudo python3 wifi_post_auth.py \
    --ssid "TargetNetwork" \
    --password "password123" \
    --interface wlan0 \
    --active \
    --out post_auth_results.json
```

#### 3. Report Generator
```bash
# Generate reports from scan data
python3 wifi_report_generator.py \
    --pre-auth wifi_scan.ndjson \
    --post-auth post_auth_scan.json \
    --output-dir reports
```

#### 4. Dashboard
```bash
# Launch real-time monitoring
python3 wifi_dashboard.py
```

---

## 🏗️ Project Architecture

```
WiFi_Security_Analyzer/
│
├── wifi_analyzer.py              # Main orchestrator script
├── wifi_sniffer.py              # Pre-auth passive scanner
├── wifi_post_auth.py            # Post-auth active scanner
├── wifi_dashboard.py            # Real-time dashboard
├── wifi_report_generator.py     # Report generator
│
├── requirements.txt             # Python dependencies
├── README.md                    # This file
├── project.md                   # Project documentation
│
├── results/                     # Scan results (auto-created)
│   └── YYYYMMDD_HHMMSS/
│       ├── wifi_scan.ndjson
│       ├── post_auth_scan.json
│       ├── capture.pcap
│       └── reports/
│           ├── wifi_security_report.html
│           ├── wifi_security_report.pdf
│           └── *.png (charts)
│
├── docs/                        # Documentation (optional)
│   ├── flow_diagrams/
│   ├── screenshots/
│   └── PRESENTATION_TEMPLATE.md
│
└── wifi-env/                    # Virtual environment
```

### Component Descriptions

| Component | Description | Input | Output |
|-----------|-------------|-------|--------|
| **wifi_analyzer.py** | Main orchestrator | CLI args | Coordinates all modules |
| **wifi_sniffer.py** | Pre-auth scanner | Interface | NDJSON, PCAP |
| **wifi_post_auth.py** | Post-auth scanner | SSID, Password | JSON |
| **wifi_report_generator.py** | Report creator | Scan data | HTML, PDF, Charts |
| **wifi_dashboard.py** | Live dashboard | NDJSON | Terminal UI |

---

## 📂 Output Files

### 1. wifi_scan.ndjson
```json
{"ts": "2025-12-08T10:30:45", "bssid": "00:11:22:33:44:55", "ssid": "MyNetwork", 
 "rssi": -45, "channel": 6, "security": "WPA2/RSN", "risk": "Low"}
```

### 2. post_auth_scan.json
```json
{
  "timestamp": "2025-12-08T10:35:22",
  "ssid": "MyNetwork",
  "connection_info": {...},
  "devices": [...],
  "vulnerabilities": [...],
  "recommendations": [...]
}
```

### 3. Reports
- `wifi_security_report.html` - Interactive web report
- `wifi_security_report.pdf` - Printable PDF report
- `risk_distribution.png` - Risk pie chart
- `channel_distribution.png` - Channel congestion bar chart
- `security_types.png` - Security types chart

---

## 🔍 Interpretation Guide

### Risk Levels

| Risk | Description | Examples |
|------|-------------|----------|
| **High** | Critical security issues | Open networks, WEP encryption, insecure services |
| **Medium** | Potential vulnerabilities | WPA, unencrypted management interfaces |
| **Low** | Generally secure | WPA2/WPA3, proper configuration |
| **Unknown** | Insufficient data | Hidden SSIDs, incomplete scan |

### Security Types

- **Open**: No encryption (⚠️ HIGH RISK)
- **WEP**: Outdated, easily cracked (⚠️ HIGH RISK)
- **WPA**: Better than WEP but still vulnerable
- **WPA2/RSN**: Current standard, generally secure
- **WPA3**: Latest standard, most secure

### Common Findings

1. **Open Networks**: Immediate security risk
2. **Weak Encryption**: WEP or basic WPA
3. **Channel Congestion**: Multiple APs on same channel
4. **Duplicate SSIDs**: Possible rogue AP or misconfiguration
5. **Insecure Services**: Telnet, FTP, unencrypted management

---

## 🐛 Troubleshooting

### Issue: "Permission denied" errors

**Solution**:
```bash
# Ensure running with sudo
sudo python3 wifi_analyzer.py ...
```

### Issue: Interface not found

**Solution**:
```bash
# List interfaces
iw dev

# Enable monitor mode properly
sudo airmon-ng check kill
sudo airmon-ng start wlan0
```

### Issue: No networks detected

**Solution**:
```bash
# Check if interface is in monitor mode
iw dev

# Verify channels
sudo iw dev wlan0mon info

# Try different channel
sudo iw dev wlan0mon set channel 6
```

### Issue: Connection failed (post-auth)

**Solution**:
```bash
# Disable monitor mode first
sudo airmon-ng stop wlan0mon

# Use managed mode interface (wlan0)
sudo python3 wifi_post_auth.py --interface wlan0 ...
```

### Issue: ModuleNotFoundError

**Solution**:
```bash
# Ensure in virtual environment
source wifi-env/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: Scapy capture errors

**Solution**:
```bash
# Ensure no interference
sudo systemctl stop NetworkManager
sudo airmon-ng check kill

# Restart in monitor mode
sudo airmon-ng start wlan0
```

---

## 🤝 Contributing

This is an educational project. Contributions are welcome!

### How to Contribute

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Code Style

- Follow PEP 8 for Python code
- Add docstrings to all functions
- Include comments for complex logic
- Test your changes before submitting

---

## 📚 References

### WiFi Security Standards
- IEEE 802.11 Standards: https://www.ieee802.org/11/
- WiFi Alliance: https://www.wi-fi.org/

### Tools & Libraries
- Scapy Documentation: https://scapy.readthedocs.io/
- Aircrack-ng Suite: https://www.aircrack-ng.org/
- NetworkManager: https://networkmanager.dev/

### Learning Resources
- OWASP Wireless Security: https://owasp.org/www-community/controls/Wireless_Security
- NIST Cybersecurity Framework: https://www.nist.gov/cyberframework

### Legal & Ethical Hacking
- EC-Council: https://www.eccouncil.org/
- SANS Institute: https://www.sans.org/

---

## 📄 License

This project is intended for **educational purposes only**. 

Copyright © 2025 Group D - WiFi Security Analyzer Team

**Academic Use**: Freely usable for educational and research purposes with proper attribution.

**Commercial Use**: Not permitted without explicit written permission.

---

## 👥 Team

**Group D Members:**
- **Ali Aboelela** (221004293) - System Architecture & Pre-Auth Scanner
- **Amer Ashoush** (221006722) - Post-Auth Scanner & Vulnerability Analysis
- **Karim Elmasry** (221005999) - Report Generation & Visualization
- **Omar Hamdy** (221006553) - Dashboard & User Interface

**Instructors:**
- Dr. Mahmoud Alnaqa
- Dr. Hesham El-Badawy

---

## 📞 Support

For questions or issues:
- 📧 Email: [team-email]
- 🐛 Issues: [GitHub Issues]
- 📖 Documentation: See `/docs` directory

---

## 🎓 Acknowledgments

Special thanks to:
- Dr. Mahmoud Alnaqa and Dr. Hesham El-Badawy for guidance and support
- The open-source security community
- Scapy, NetworkManager, and all the tools we build upon

---

**⚠️ Remember: Use responsibly, legally, and ethically. Happy learning! 🛡️**

---

## 🔀 Flow Diagrams

High-level flow charts for each phase are available in `docs/flow_diagrams/`:
- `pre_auth_flow.md` – Passive scanning pipeline
- `post_auth_flow.md` – Authenticated scanning and checks
- `report_flow.md` – Report generation pipeline

Use these as references for presentations and documentation.
