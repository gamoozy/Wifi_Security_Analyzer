# 🚀 Quick Start - One-Command Setup & Run

## For Kali Linux / Ubuntu / Debian Systems

### 📥 Step 1: Transfer Project to Linux

**Option A: Using SCP from macOS**
```bash
# On macOS:
scp -r /Users/gamoozy/cps_project/Wifi_Security_Analyzer user@linux-ip:~/
```

**Option B: Using Git**
```bash
# On Linux:
git clone https://github.com/yourusername/Wifi_Security_Analyzer.git
cd Wifi_Security_Analyzer
```

**Option C: Using Shared Folder (VM)**
```bash
# On Linux VM:
cp -r /mnt/hgfs/Wifi_Security_Analyzer ~/
cd ~/Wifi_Security_Analyzer
```

---

## ⚡ Step 2: Run One-Command Setup

### **Single Command** (Installs Everything & Runs Scanner)

```bash
cd ~/Wifi_Security_Analyzer
sudo ./setup_and_run.sh
```

That's it! This single script will:

✅ **Install all system dependencies** (aircrack-ng, wireless tools, etc.)  
✅ **Install WiFi adapter drivers** (RTL8814AU for AWUS1900, RTL8187 for AWUS036H)  
✅ **Create Python virtual environment**  
✅ **Install all Python packages** (scapy, matplotlib, rich, etc.)  
✅ **Detect your WiFi adapters**  
✅ **Present interactive menu** to run scans  
✅ **Generate reports automatically**  

---

## 🎮 Interactive Menu Options

After setup completes, you'll see:

```
What would you like to do?

  1) Run Pre-Auth Scan (60 seconds, generate report)
  2) Run Full Security Assessment (with post-auth testing)
  3) Run Long Scan (5 minutes, comprehensive)
  4) Generate report from existing data
  5) Custom command (advanced)
  6) Exit (manual operation)

Enter your choice [1-6]:
```

### **Option 1: Quick Scan** (Recommended for first test)
- Scans for 60 seconds
- Automatically enables monitor mode
- Generates HTML report with charts
- **No user input required!**

### **Option 2: Full Assessment**
- Pre-auth + post-auth scanning
- Prompts for network SSID and password
- Comprehensive security report
- **Only use on networks you own!**

### **Option 3: Long Scan**
- 5-minute comprehensive scan
- More networks detected
- Better statistics

### **Option 4: Report Only**
- Use existing wifi_scan.ndjson
- Generate report without scanning

### **Option 5: Custom**
- Advanced users
- Full control over parameters

### **Option 6: Manual Mode**
- Shows manual commands
- For learning/debugging

---

## 📋 What Gets Installed

### System Tools:
- aircrack-ng (WiFi security tools)
- wireless-tools (iwconfig, etc.)
- iw (modern wireless tools)
- network-manager (nmcli)
- tcpdump (packet capture)
- python3, pip, venv

### WiFi Drivers:
- realtek-rtl88xxau-dkms (AWUS1900 - RTL8814AU)
- rtl8187 (AWUS036H - built into kernel)

### Python Packages:
- scapy (packet manipulation)
- matplotlib (charts)
- rich (terminal UI)
- pyyaml (config)
- reportlab (PDF)
- And 10+ more...

---

## 🎯 Example Usage

### First Time Setup & Scan:
```bash
# Transfer project to Linux (if not already there)
cd ~
scp -r user@macos:~/cps_project/Wifi_Security_Analyzer .

# Run one-command setup
cd Wifi_Security_Analyzer
sudo ./setup_and_run.sh

# Choose option 1 (Quick Scan)
# Wait 60 seconds
# Report generated automatically!
```

### Subsequent Runs (After Initial Setup):
```bash
cd ~/Wifi_Security_Analyzer
sudo ./setup_and_run.sh

# Dependencies already installed, script will skip to menu
# Choose your scan option
```

---

## 📊 Expected Output

```
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║        🛡️  WiFi Security Analyzer - Auto Setup & Run  🛡️         ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝

[1/6] Updating system packages...
✓ System updated

[2/6] Installing wireless tools and dependencies...
✓ System tools installed

[3/6] Installing WiFi adapter drivers...
✓ RTL8814AU driver installed (AWUS1900)
✓ Driver installation complete

[4/6] Setting up Python virtual environment...
   Installing Python packages (this may take 2-3 minutes)...
✓ Python environment ready

[5/6] Checking WiFi adapters...
✓ Found 2 WiFi adapter(s):
   • Bus 001 Device 005: ID 0bda:8813 Realtek Semiconductor Corp.
   • Bus 001 Device 004: ID 0bda:8187 Realtek Semiconductor Corp.

✓ Wireless interfaces detected:
   • wlan0 (driver: rtl8187)
   • wlan1 (driver: 88XXau)

[6/6] Preparing system for WiFi scanning...
✓ System ready for WiFi scanning

╔══════════════════════════════════════════════════════════════════╗
║                  ✅ INSTALLATION COMPLETE!                        ║
╚══════════════════════════════════════════════════════════════════╝

What would you like to do?
  [Menu appears here]
```

---

## 🔧 Manual Commands (If Needed)

If you prefer manual control:

### Enable Monitor Mode:
```bash
sudo airmon-ng start wlan1
```

### Run WiFi Analyzer:
```bash
cd ~/Wifi_Security_Analyzer
source wifi-env/bin/activate
sudo $(which python3) wifi_analyzer.py \
    --interface wlan1mon \
    --scan-time 60 \
    --report
```

### Stop Monitor Mode:
```bash
sudo airmon-ng stop wlan1mon
```

---

## 📂 Results Location

After scanning, results are saved in:
```
~/Wifi_Security_Analyzer/results/scan_YYYYMMDD_HHMMSS/
├── reports/
│   └── wifi_security_report.html  (1.4 MB with embedded charts)
├── wifi_scan.ndjson               (raw scan data)
├── REPORT_SUMMARY.txt             (text summary)
└── capture.pcap                   (if --pcap used)
```

### View Report:
```bash
firefox results/scan_*/reports/wifi_security_report.html
```

### View Summary:
```bash
cat results/scan_*/REPORT_SUMMARY.txt
```

---

## ⚠️ Troubleshooting

### "No wireless interface found"
```bash
# Check USB connection
lsusb | grep -i realtek

# Check if drivers loaded
lsmod | grep rtl

# Reload drivers
sudo modprobe rtl8187
sudo modprobe 88XXau
```

### "Permission denied"
```bash
# Must run with sudo
sudo ./setup_and_run.sh
```

### "Monitor mode failed"
```bash
# Kill interfering processes
sudo airmon-ng check kill

# Try manual mode
sudo airmon-ng start wlan1
iwconfig wlan1mon  # Verify it's in monitor mode
```

---

## 🎓 Complete Workflow

```mermaid
graph TD
    A[Transfer Project to Linux] --> B[cd Wifi_Security_Analyzer]
    B --> C[sudo ./setup_and_run.sh]
    C --> D{First Run?}
    D -->|Yes| E[Install Dependencies 2-3 min]
    D -->|No| F[Skip to Menu]
    E --> F
    F --> G[Choose Scan Option]
    G --> H[Scanning... 60-300s]
    H --> I[Generate Reports]
    I --> J[View Results]
    J --> K{Run Again?}
    K -->|Yes| C
    K -->|No| L[Done!]
```

---

## 💡 Pro Tips

1. **First Test**: Use Option 1 (Quick Scan) to verify everything works
2. **Best Adapter**: Use AWUS1900 (wlan1) for better range and dual-band
3. **Longer Scans**: Option 3 (5 minutes) finds more networks
4. **Multiple Adapters**: Run script twice with different interfaces to compare
5. **Save Results**: Results are timestamped, never overwritten

---

## 📞 Support

If you encounter any issues:

1. **Check the logs**: Terminal output shows detailed errors
2. **Verify adapters**: `lsusb | grep -i realtek`
3. **Check drivers**: `lsmod | grep rtl`
4. **Re-run script**: `sudo ./setup_and_run.sh` (safe to run multiple times)
5. **Manual mode**: Choose option 6 to see manual commands

---

## 🎯 Summary

**One command does it all:**
```bash
sudo ./setup_and_run.sh
```

**That's literally it!** The script handles:
- ✅ All installations
- ✅ Driver setup
- ✅ Python environment
- ✅ Interface detection
- ✅ Monitor mode
- ✅ Scanning
- ✅ Report generation

**No configuration needed. No manual steps. Just run and choose from menu!** 🚀
