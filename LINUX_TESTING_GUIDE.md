# WiFi Security Analyzer - Linux Testing Guide

## 📋 Prerequisites Checklist

Before starting, ensure you have:
- ✅ Linux system (VM, dual-boot, or native)
- ✅ AWUS1900 adapter plugged in
- ✅ AWUS036H adapter plugged in
- ✅ Root/sudo access
- ✅ Project files transferred from macOS

---

## 🚀 Step 1: Transfer Project Files to Linux

### Option A: Using Git (Recommended)
```bash
# On Linux machine:
cd ~
git clone https://github.com/yourusername/Wifi_Security_Analyzer.git
cd Wifi_Security_Analyzer
```

### Option B: Using SCP from macOS
```bash
# On macOS terminal:
# Replace 'user' and 'linux-ip' with your Linux credentials
scp -r /Users/gamoozy/cps_project/Wifi_Security_Analyzer user@linux-ip:~/

# Then on Linux:
cd ~/Wifi_Security_Analyzer
```

### Option C: Using Shared Folder (VMware/VirtualBox)
```bash
# On Linux VM:
# Shared folder typically auto-mounts to /mnt/hgfs/Wifi_Security_Analyzer (VMware)
# or /media/sf_Wifi_Security_Analyzer (VirtualBox)

cp -r /mnt/hgfs/Wifi_Security_Analyzer ~/
cd ~/Wifi_Security_Analyzer
```

### Option D: Using USB Drive
```bash
# 1. Copy project to USB on macOS
# 2. Plug USB into Linux machine
# 3. Mount and copy

lsblk  # Find your USB device (e.g., sdb1)
sudo mount /dev/sdb1 /mnt
cp -r /mnt/Wifi_Security_Analyzer ~/
cd ~/Wifi_Security_Analyzer
```

---

## 🔧 Step 2: Install Required Drivers & Tools

### A. Update System
```bash
sudo apt update && sudo apt upgrade -y
```

### B. Install Wireless Tools
```bash
# Essential wireless utilities
sudo apt install -y aircrack-ng wireless-tools net-tools

# Network management
sudo apt install -y network-manager iw ethtool

# Additional tools
sudo apt install -y tshark tcpdump
```

### C. Install Driver for AWUS1900 (RTL8814AU)
```bash
# Method 1: Using DKMS package (Recommended)
sudo apt install -y realtek-rtl88xxau-dkms

# If not available, use manual installation:
cd /tmp
git clone https://github.com/aircrack-ng/rtl8812au.git
cd rtl8812au
sudo make dkms_install

# Reboot after driver installation
sudo reboot
```

### D. AWUS036H Driver (Usually Pre-installed)
```bash
# RTL8187 driver is typically included in Linux kernel
# Verify it's loaded:
lsmod | grep rtl8187

# If not loaded, load manually:
sudo modprobe rtl8187
```

---

## 🔍 Step 3: Verify Adapters Are Detected

### Check USB Devices
```bash
# List USB devices
lsusb

# You should see:
# AWUS1900: Bus XXX Device XXX: ID 0bda:8813 Realtek Semiconductor Corp.
# AWUS036H: Bus XXX Device XXX: ID 0bda:8187 Realtek Semiconductor Corp.
```

### Check Wireless Interfaces
```bash
# List all wireless interfaces
iwconfig

# Expected output:
# wlan0     IEEE 802.11  ESSID:off/any  
# wlan1     IEEE 802.11  ESSID:off/any

# Alternatively:
ip link show | grep wlan
ifconfig -a | grep wlan
```

### Check Interface Details
```bash
# Get detailed info about each adapter
sudo iw dev

# Check supported modes (should include "monitor")
sudo iw list | grep -A 8 "Supported interface modes"
```

### Identify Which Adapter is Which
```bash
# Check by chipset
sudo lshw -C network | grep -A 10 "Wireless"

# Or use ethtool
sudo ethtool -i wlan0
sudo ethtool -i wlan1

# AWUS1900 (RTL8814AU): driver: 88XXau or rtl88xxau
# AWUS036H (RTL8187): driver: rtl8187
```

---

## 🐍 Step 4: Setup Python Environment

### A. Create Virtual Environment
```bash
cd ~/Wifi_Security_Analyzer

# Create virtual environment
python3 -m venv wifi-env

# Activate it
source wifi-env/bin/activate
```

### B. Install Python Dependencies
```bash
# Upgrade pip
pip install --upgrade pip

# Install all required packages
pip install scapy python-dotenv rich pyyaml packaging \
    matplotlib numpy scipy reportlab aiofiles \
    fastapi uvicorn websockets pyshark iperf3 \
    sqlalchemy pydantic lxml
```

### C. Verify Scapy Works with Root
```bash
# Test Scapy with sudo (required for packet sniffing)
sudo $(which python3) -c "from scapy.all import *; print('Scapy OK')"
```

---

## 🎯 Step 5: Prepare for Testing

### A. Stop Network Manager (Important!)
```bash
# Network Manager interferes with monitor mode
sudo systemctl stop NetworkManager

# Or if you prefer to keep it running:
sudo nmcli radio wifi off
```

### B. Kill Interfering Processes
```bash
# Check for interfering processes
sudo airmon-ng check

# Kill them automatically
sudo airmon-ng check kill
```

### C. Bring Interfaces Up
```bash
# Ensure both interfaces are up
sudo ip link set wlan0 up
sudo ip link set wlan1 up
```

---

## 🧪 Step 6: Test Each Adapter Individually

### Test AWUS036H (wlan0) - Single Adapter Test
```bash
# 1. Put in monitor mode
sudo airmon-ng start wlan0

# You should see: monitor mode enabled on wlan0mon

# 2. Verify monitor mode
iwconfig wlan0mon

# Should show: Mode:Monitor

# 3. Test packet capture (30 seconds)
sudo timeout 30 tcpdump -i wlan0mon -c 100

# You should see beacon frames and probe requests

# 4. Stop monitor mode
sudo airmon-ng stop wlan0mon

# Interface returns to wlan0
```

### Test AWUS1900 (wlan1) - Single Adapter Test
```bash
# 1. Put in monitor mode
sudo airmon-ng start wlan1

# 2. Verify monitor mode
iwconfig wlan1mon

# 3. Test packet capture (30 seconds)
sudo timeout 30 tcpdump -i wlan1mon -c 100

# 4. Stop monitor mode
sudo airmon-ng stop wlan1mon
```

---

## 🚀 Step 7: Run Full WiFi Security Analyzer

### Test 1: Pre-Authentication Scan (Passive Monitoring)

```bash
cd ~/Wifi_Security_Analyzer
source wifi-env/bin/activate

# Choose which adapter to use (AWUS1900 recommended for better range)
# Let's use wlan1 (AWUS1900)

# Run pre-auth scan for 60 seconds
sudo $(which python3) wifi_analyzer.py \
    --interface wlan1 \
    --scan-time 60 \
    --pre-auth-only \
    --report

# What happens:
# 1. Puts wlan1 in monitor mode (wlan1mon)
# 2. Captures packets for 60 seconds
# 3. Analyzes WiFi networks
# 4. Generates timestamped report
# 5. Returns adapter to managed mode
```

### Monitor the Scan Progress
```bash
# In another terminal, watch the scan:
tail -f /tmp/wifi_scan.log  # If logging is enabled

# Or watch interface status:
watch -n 1 'iwconfig wlan1mon | grep -E "Mode|Channel"'
```

### Test 2: Full Security Assessment (Pre-Auth + Post-Auth)

```bash
# IMPORTANT: Post-auth testing connects to networks
# Only test on networks you own or have permission to test!

sudo $(which python3) wifi_analyzer.py \
    --interface wlan1 \
    --scan-time 120 \
    --target-ssid "YourTestNetwork" \
    --wifi-password "YourPassword" \
    --report

# This will:
# 1. Do pre-auth scan (monitor mode)
# 2. Connect to target network
# 3. Run post-authentication tests:
#    - Speed test (iperf3)
#    - DNS security
#    - Gateway analysis
#    - Traffic capture
# 4. Generate comprehensive report
```

### Test 3: Dashboard Mode (Real-Time Monitoring)

```bash
# Terminal 1: Start sniffer
sudo $(which python3) wifi_sniffer.py --interface wlan1 --duration 300

# Terminal 2: Start dashboard
python3 wifi_dashboard.py

# Dashboard shows real-time statistics:
# - Networks discovered
# - Security protocols
# - Signal strengths
# - Channel usage
# - Risk levels
```

---

## 📊 Step 8: View Results

### Check Generated Files
```bash
# Results are in timestamped directories
ls -la results/

# Example: results/scan_20251208_143052/
# Contains:
#   - wifi_security_report.html
#   - wifi_scan.ndjson
#   - wifi_packets.pcap
#   - REPORT_SUMMARY.txt
#   - charts/ (5 PNG files)
```

### Open HTML Report
```bash
# If you have GUI:
firefox results/scan_*/wifi_security_report.html

# Or use links/lynx for terminal viewing:
links results/scan_*/wifi_security_report.html

# Or transfer back to macOS for viewing:
# See Step 9
```

### View Summary
```bash
cat results/scan_*/REPORT_SUMMARY.txt
```

### Analyze PCAP File
```bash
# View captured packets
sudo tcpdump -r results/scan_*/wifi_packets.pcap | head -50

# Or use Wireshark (if GUI available)
wireshark results/scan_*/wifi_packets.pcap
```

---

## 🔄 Step 9: Transfer Results Back to macOS

### Option A: SCP to macOS
```bash
# On Linux:
scp -r ~/Wifi_Security_Analyzer/results/scan_* user@mac-ip:~/Downloads/

# On macOS:
open ~/Downloads/scan_*/wifi_security_report.html
```

### Option B: Shared Folder (VM)
```bash
# Copy to shared folder
cp -r results/scan_* /mnt/hgfs/shared/

# Access from macOS in VMware shared folder
```

### Option C: Git Commit (if using version control)
```bash
# On Linux:
cd ~/Wifi_Security_Analyzer
git add results/
git commit -m "WiFi scan results - $(date)"
git push

# On macOS:
cd /Users/gamoozy/cps_project/Wifi_Security_Analyzer
git pull
open results/scan_*/wifi_security_report.html
```

---

## 🎓 Step 10: Advanced Testing Scenarios

### Scenario 1: Compare Both Adapters
```bash
# Test with AWUS036H (2.4GHz focused)
sudo $(which python3) wifi_analyzer.py \
    --interface wlan0 \
    --scan-time 60 \
    --pre-auth-only \
    --report

# Test with AWUS1900 (dual-band, better range)
sudo $(which python3) wifi_analyzer.py \
    --interface wlan1 \
    --scan-time 60 \
    --pre-auth-only \
    --report

# Compare results:
diff results/scan_*/REPORT_SUMMARY.txt
```

### Scenario 2: Long-Duration Monitoring
```bash
# 10-minute scan for comprehensive analysis
sudo $(which python3) wifi_analyzer.py \
    --interface wlan1 \
    --scan-time 600 \
    --pre-auth-only \
    --report
```

### Scenario 3: Targeted Network Analysis
```bash
# Focus on specific SSID
sudo $(which python3) wifi_analyzer.py \
    --interface wlan1 \
    --scan-time 120 \
    --target-ssid "TestNetwork" \
    --report
```

### Scenario 4: Channel-Specific Capture
```bash
# Monitor specific channel (e.g., channel 6)
sudo $(which python3) wifi_sniffer.py \
    --interface wlan1 \
    --channel 6 \
    --duration 300 \
    --output channel6_scan.ndjson

# Generate report from channel-specific data
python3 wifi_report_generator.py \
    --pre-auth channel6_scan.ndjson \
    --output-dir channel6_results
```

---

## 🐛 Troubleshooting

### Issue 1: "No such device wlan0"
```bash
# Solution: Check USB connection and drivers
lsusb
sudo modprobe rtl8187  # For AWUS036H
sudo modprobe 88XXau   # For AWUS1900
sudo reboot
```

### Issue 2: "Monitor mode not supported"
```bash
# Check supported modes
sudo iw phy | grep -A 10 "Supported interface modes"

# If monitor not listed, driver issue:
sudo dkms status  # Check driver status
sudo apt install --reinstall realtek-rtl88xxau-dkms
```

### Issue 3: "Operation not permitted"
```bash
# Must run with sudo
sudo $(which python3) wifi_analyzer.py ...

# Or activate venv and run directly:
source wifi-env/bin/activate
sudo -E python3 wifi_analyzer.py ...
```

### Issue 4: "Device or resource busy"
```bash
# Kill interfering processes
sudo airmon-ng check kill

# Stop NetworkManager
sudo systemctl stop NetworkManager

# Restart interface
sudo ip link set wlan1 down
sudo ip link set wlan1 up
```

### Issue 5: "No packets captured"
```bash
# Check if interface is in monitor mode
iwconfig wlan1mon

# Check channel hopping is working
watch -n 1 'iwconfig wlan1mon | grep Channel'

# Try manual channel setting
sudo iw dev wlan1mon set channel 6
```

### Issue 6: "ImportError: No module named scapy"
```bash
# Ensure virtual environment is activated
source wifi-env/bin/activate

# Verify scapy installation
pip list | grep scapy

# Reinstall if needed
pip install --force-reinstall scapy
```

---

## 📈 Performance Tips

### Maximize Detection Range
```bash
# Use AWUS1900 for best results (dual-band, high power)
# Position adapter away from metal/USB 3.0 interference
# Use USB 2.0 port if available (less interference)

# Increase scan time for more networks
sudo $(which python3) wifi_analyzer.py \
    --interface wlan1 \
    --scan-time 300 \
    --report
```

### Optimize Packet Capture
```bash
# For high-traffic environments, increase buffer
sudo sysctl -w net.core.rmem_max=134217728
sudo sysctl -w net.core.rmem_default=134217728

# Check packet loss
sudo tcpdump -i wlan1mon -c 1000 -vv 2>&1 | grep dropped
```

### Multi-Adapter Simultaneous Capture
```bash
# Terminal 1: AWUS036H on 2.4GHz
sudo $(which python3) wifi_sniffer.py \
    --interface wlan0 \
    --duration 300 \
    --output scan_24ghz.ndjson

# Terminal 2: AWUS1900 on 5GHz
sudo $(which python3) wifi_sniffer.py \
    --interface wlan1 \
    --duration 300 \
    --output scan_5ghz.ndjson

# Merge results (if needed)
cat scan_24ghz.ndjson scan_5ghz.ndjson > combined_scan.ndjson
python3 wifi_report_generator.py --pre-auth combined_scan.ndjson
```

---

## ✅ Quick Test Checklist

Run this complete test sequence to verify everything works:

```bash
#!/bin/bash
# Complete WiFi Security Analyzer Test Script

echo "=== WiFi Security Analyzer Test ==="
echo

echo "[1/8] Checking adapters..."
lsusb | grep -i realtek
iwconfig | grep -i wlan

echo "[2/8] Killing interfering processes..."
sudo airmon-ng check kill

echo "[3/8] Activating Python environment..."
cd ~/Wifi_Security_Analyzer
source wifi-env/bin/activate

echo "[4/8] Testing AWUS036H (wlan0)..."
sudo airmon-ng start wlan0
sleep 2
iwconfig wlan0mon
sudo airmon-ng stop wlan0mon

echo "[5/8] Testing AWUS1900 (wlan1)..."
sudo airmon-ng start wlan1
sleep 2
iwconfig wlan1mon
sudo airmon-ng stop wlan1mon

echo "[6/8] Running 60-second pre-auth scan..."
sudo $(which python3) wifi_analyzer.py \
    --interface wlan1 \
    --scan-time 60 \
    --pre-auth-only \
    --report

echo "[7/8] Checking results..."
ls -lh results/scan_*/

echo "[8/8] Displaying summary..."
cat results/scan_*/REPORT_SUMMARY.txt

echo
echo "=== Test Complete ==="
echo "View report: firefox results/scan_*/wifi_security_report.html"
```

Save as `test_wifi_analyzer.sh`, make executable, and run:
```bash
chmod +x test_wifi_analyzer.sh
./test_wifi_analyzer.sh
```

---

## 🎯 Expected Results

After a successful 60-second scan, you should see:

```
Networks Detected: 20-100+ (depends on location)
Security Protocols: WPA2, WPA3, WEP, Open
Channels: 2.4GHz (1-13), 5GHz (36-165)
Risk Levels: High, Medium, Low
Signal Strength: -30 to -90 dBm

Generated Files:
├── wifi_security_report.html (1.4 MB with embedded images)
├── wifi_scan.ndjson (10-100 KB depending on networks)
├── wifi_packets.pcap (varies with traffic)
├── REPORT_SUMMARY.txt (1-2 KB)
└── charts/
    ├── risk_distribution.png (200KB, 300 DPI)
    ├── channel_usage.png (150KB, 300 DPI)
    ├── security_protocols.png (175KB, 300 DPI)
    ├── signal_strength.png (290KB, 300 DPI)
    └── detection_timeline.png (225KB, 300 DPI)
```

---

## 🔐 Security & Ethics Reminder

⚠️ **IMPORTANT:** This tool is for **educational** and **authorized testing** only!

**Legal Testing:**
- ✅ Your own networks
- ✅ Networks with written permission
- ✅ Lab environments
- ✅ Educational authorized settings

**Illegal/Unethical:**
- ❌ Neighbor's WiFi without permission
- ❌ Public networks without authorization
- ❌ Corporate networks without approval
- ❌ Any unauthorized access attempts

**Always:**
- Get written permission before testing
- Document authorization
- Follow local laws and regulations
- Use responsibly

---

## 📚 Additional Resources

- **Aircrack-ng Documentation**: https://www.aircrack-ng.org/documentation.html
- **Scapy Tutorial**: https://scapy.readthedocs.io/
- **WiFi Security Standards**: https://www.wi-fi.org/discover-wi-fi/security
- **NIST Wireless Security**: https://csrc.nist.gov/publications/

---

## 🆘 Need Help?

If you encounter issues:

1. **Check logs**: Look for error messages in terminal output
2. **Verify drivers**: `lsmod | grep -i rtl`
3. **Test adapters**: `sudo airmon-ng start wlan0` (should work without errors)
4. **Check permissions**: All commands require `sudo`
5. **Review this guide**: Follow steps in exact order

**Common Success Indicators:**
- `iwconfig` shows wlan0 and wlan1
- `sudo airmon-ng start wlan1` creates wlan1mon
- `iwconfig wlan1mon` shows Mode:Monitor
- Scan produces results/scan_TIMESTAMP/ directory
- HTML report opens in browser

Good luck with your WiFi security testing! 🚀🔒
