# WiFi Security Analyzer - macOS Setup Guide

## ⚠️ Important: macOS Limitations

**macOS does NOT support monitor mode on external USB WiFi adapters** due to system restrictions. This is a fundamental limitation of macOS, not the hardware.

### Why macOS Won't Work for This Project:
1. **No Monitor Mode**: macOS does not allow WiFi adapters (internal or external) to enter monitor mode
2. **Driver Limitations**: Third-party USB WiFi drivers for macOS are limited and don't support packet injection/monitor mode
3. **System Integrity Protection**: macOS SIP prevents low-level network access required for security testing

---

## ✅ Recommended Solutions

### Option 1: Use Linux (Virtual Machine on Mac)
**Best for keeping macOS as primary OS**

#### A. VMware Fusion / Parallels Desktop
```bash
# 1. Install VMware Fusion or Parallels Desktop
# 2. Create Ubuntu/Kali Linux VM
# 3. Enable USB passthrough for AWUS adapters
# 4. In VM, the adapters will work natively

# USB Passthrough Settings:
# - VM Settings → USB & Bluetooth → Enable USB 3.0
# - Connect AWUS1900 and AWUS036H
# - Select "Connect to Linux" when prompted
```

#### B. UTM (Free Alternative)
```bash
# 1. Install UTM from App Store or utm.app
# 2. Create Kali Linux ARM64 VM (for Apple Silicon) or x86_64 (for Intel)
# 3. Enable USB passthrough
# 4. Pass through AWUS adapters to VM
```

---

### Option 2: Dual Boot Linux on Mac
**Best for native performance**

#### For Intel Macs:
```bash
# 1. Download Ubuntu 22.04 LTS or Kali Linux
# 2. Create bootable USB with balenaEtcher
# 3. Install Linux alongside macOS (dual boot)
# 4. Boot into Linux when doing WiFi security work
```

#### For Apple Silicon (M1/M2/M3) Macs:
```bash
# Use Asahi Linux (Linux for Apple Silicon)
# https://asahilinux.org/

# Note: USB WiFi adapter support may vary on ARM64
# Check compatibility first
```

---

### Option 3: Use Separate Linux Machine
**Best for dedicated security work**

- Raspberry Pi 4/5 with Kali Linux
- Old laptop with Ubuntu/Kali
- Dedicated security testing machine

---

## 🔧 If You Still Want to Try on macOS (Limited)

### What CAN Work on macOS:
1. **AWUS036H** (RTL8187) - Plug and play for **basic scanning only**
   - Can detect networks
   - **Cannot** do monitor mode
   - **Cannot** do packet injection
   - **Cannot** do channel hopping properly

2. **AWUS1900** (RTL8814AU) - **NO macOS driver support**
   - Realtek does not provide macOS drivers
   - No reliable third-party drivers available
   - Will not work at all on macOS

### AWUS036H Limited Setup (macOS):
```bash
# 1. Plug in AWUS036H
# 2. Check if detected
system_profiler SPUSBDataType | grep -i "wireless\|802.11"

# 3. Check network interfaces
ifconfig | grep -E "^[a-z]" | cut -d: -f1

# 4. Try to scan (very limited)
airport -s  # Built-in macOS WiFi scanning

# This will NOT support:
# - Monitor mode (required for this project)
# - Packet capture
# - Channel hopping
# - Security testing features
```

---

## 🎯 Recommended Workflow for Mac Users

### 1. Development on macOS ✓
```bash
# Edit Python code
# View reports
# Test report generation with sample data
# Git operations
```

### 2. Security Testing on Linux ✓
```bash
# Boot Linux VM or dual-boot
# Run actual WiFi scans
# Perform security assessments
# Generate reports from real data
```

### 3. Analysis on macOS ✓
```bash
# Copy results from Linux to macOS
# View HTML reports
# Present findings
# Archive results
```

---

## 📦 Current Project Status on Your Mac

### ✅ What Works:
- Python development environment
- Code editing and testing
- Report generation from existing data
- Viewing HTML reports
- Dashboard (if you have scan data)

### ❌ What Doesn't Work:
- Live WiFi scanning with monitor mode
- Packet capture (PCAP)
- Pre-authentication scanning (wifi_sniffer.py)
- Post-authentication testing (requires specific network access)
- Real security assessment

---

## 🚀 Quick Start: Testing with Sample Data on macOS

You can still test the report generator with the existing `wifi_scan.ndjson`:

```bash
cd /Users/gamoozy/cps_project/Wifi_Security_Analyzer

# Generate reports from sample data
python3 wifi_report_generator.py --pre-auth wifi_scan.ndjson --output-dir macos_test

# View dashboard with sample data
python3 wifi_dashboard.py

# Open generated report
open macos_test/wifi_security_report.html
```

---

## 🐧 Setting Up Linux VM on Mac (Recommended)

### Step-by-Step: VMware Fusion

1. **Install VMware Fusion**
   - Download from [vmware.com](https://www.vmware.com/products/fusion.html)
   - Free for personal use

2. **Download Kali Linux**
   ```bash
   # Download Kali Linux VM image
   # https://www.kali.org/get-kali/#kali-virtual-machines
   # Choose: VMware 64-bit (Kali-Linux-2024.x-vmware-amd64.7z)
   ```

3. **Import VM**
   - Extract the .7z file
   - Open .vmx file with VMware Fusion
   - Start VM

4. **Setup USB Passthrough**
   ```bash
   # In VMware Fusion:
   # Virtual Machine → USB & Bluetooth → Enable
   # Plug in AWUS1900 and AWUS036H
   # VM → Removable Devices → Select both adapters
   ```

5. **Install Drivers in Linux VM**
   ```bash
   # Inside Kali Linux VM:
   sudo apt update
   sudo apt install -y realtek-rtl88xxau-dkms
   sudo apt install -y linux-headers-$(uname -r)
   sudo reboot
   
   # After reboot, check:
   iwconfig
   # Should see wlan0, wlan1 or similar
   ```

6. **Transfer Project to VM**
   ```bash
   # Option A: Use shared folders (VMware Fusion)
   # Option B: Git clone in VM
   git clone <your-repo-url>
   
   # Option C: Use scp from macOS
   scp -r ~/cps_project/Wifi_Security_Analyzer user@vm-ip:~/
   ```

7. **Run WiFi Analyzer in VM**
   ```bash
   cd Wifi_Security_Analyzer
   
   # Put adapter in monitor mode
   sudo airmon-ng start wlan0
   
   # Run scan
   sudo python3 wifi_analyzer.py --interface wlan0mon --scan-time 60 --report
   
   # View results
   ls -la results/
   ```

---

## 📊 Current Test Results Available

Your existing `wifi_scan.ndjson` contains:
- **87 networks** detected
- **18 channels** in use
- **4 high-risk** networks
- Signal strength data
- Security protocol information

You can generate and view reports with this data on macOS without any adapters!

```bash
# Generate fresh report now
python3 wifi_report_generator.py --pre-auth wifi_scan.ndjson --output-dir current_test

# View it
open current_test/wifi_security_report.html
```

---

## ⚡ Quick Decision Guide

**Choose your path:**

1. **"I just want to see the project work"**
   → Use existing sample data on macOS ✓

2. **"I want to do real WiFi testing occasionally"**
   → Setup Linux VM (VMware Fusion) ✓

3. **"I need professional security testing"**
   → Dedicated Linux machine or dual-boot ✓

4. **"I want the best of both worlds"**
   → Develop on macOS, test in Linux VM ✓✓✓ (RECOMMENDED)

---

## 🆘 Need Help?

### Common Issues:

**"My AWUS036H isn't detected on macOS"**
- It may show up but won't support monitor mode
- Use `system_profiler SPUSBDataType` to verify connection
- You'll see it as a USB device but can't use it for this project

**"Can I use my Mac's built-in WiFi?"**
- No, macOS doesn't allow monitor mode even on built-in adapters
- Built-in WiFi is locked down by Apple

**"What about using Wireshark on macOS?"**
- Wireshark can capture on the current connected network
- But cannot do passive monitoring of all networks
- Not suitable for security assessment

---

## 📚 Additional Resources

- [Kali Linux Documentation](https://www.kali.org/docs/)
- [VMware Fusion Guide](https://docs.vmware.com/en/VMware-Fusion/index.html)
- [Aircrack-ng macOS Limitations](https://www.aircrack-ng.org/doku.php?id=compatibility_drivers)
- [Monitor Mode Requirements](https://www.aircrack-ng.org/doku.php?id=monitor_mode)

---

**Bottom Line:** For this WiFi Security Analyzer project to work properly, you **must use Linux**. macOS is great for development and viewing results, but the actual security testing requires Linux with proper driver support.
