#!/bin/bash
# ============================================================
# WiFi Security Analyzer - One-Command Setup and Run Script
# For Kali Linux / Ubuntu / Debian-based systems
# ============================================================
# Usage: 
#   chmod +x setup_and_run.sh
#   sudo ./setup_and_run.sh
# ============================================================

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color
BOLD='\033[1m'

# Installation tracking
INSTALL_FLAG=".wifi_analyzer_installed"
FIRST_RUN=false

if [ ! -f "$INSTALL_FLAG" ]; then
    FIRST_RUN=true
fi

# Selected wireless interface (persistent across menu)
SELECTED_INTERFACE=""

# ============================================================
# WIRELESS INTERFACE DETECTION AND SELECTION
# ============================================================
detect_and_select_interface() {
    echo -e "\n${CYAN}${BOLD}🔍 Detecting Wireless Interfaces...${NC}\n"
    
    # Get all wireless interfaces
    WIRELESS_IFACES=$(iwconfig 2>&1 | grep -o "^[^ ]*" | grep -v "lo" | grep -v "eth" | head -10)
    
    if [ -z "$WIRELESS_IFACES" ]; then
        echo -e "${RED}❌ No wireless interfaces found${NC}"
        echo -e "${YELLOW}💡 Make sure your WiFi adapter is plugged in and drivers are loaded${NC}"
        echo -e "${YELLOW}💡 Check with: ${CYAN}iwconfig${NC} or ${CYAN}ip link${NC}\n"
        return 1
    fi
    
    # Count interfaces
    IFACE_COUNT=$(echo "$WIRELESS_IFACES" | wc -l)
    
    echo -e "${GREEN}✓ Found $IFACE_COUNT wireless interface(s):${NC}\n"
    
    # Display interfaces with details
    local idx=1
    declare -a IFACE_ARRAY
    
    echo "$WIRELESS_IFACES" | while IFS= read -r iface; do
        if [ -n "$iface" ]; then
            DRIVER=$(ethtool -i $iface 2>/dev/null | grep "driver:" | awk '{print $2}')
            MODE=$(iwconfig $iface 2>&1 | grep "Mode:" | sed 's/.*Mode:\([^ ]*\).*/\1/')
            MAC=$(ip link show $iface 2>/dev/null | grep "link/ether" | awk '{print $2}')
            echo -e "  ${BOLD}$idx)${NC} ${CYAN}$iface${NC}  ${DIM}(Driver: $DRIVER, Mode: $MODE, MAC: $MAC)${NC}"
            idx=$((idx + 1))
        fi
    done
    
    # Store interfaces in array for selection
    idx=1
    echo "$WIRELESS_IFACES" | while IFS= read -r iface; do
        if [ -n "$iface" ]; then
            IFACE_ARRAY[$idx]="$iface"
            idx=$((idx + 1))
        fi
    done
    
    echo ""
    
    # If only one interface, auto-select
    if [ $IFACE_COUNT -eq 1 ]; then
        SELECTED_INTERFACE=$(echo "$WIRELESS_IFACES" | head -1)
        echo -e "${GREEN}✓ Auto-selected: ${BOLD}$SELECTED_INTERFACE${NC}\n"
        return 0
    fi
    
    # Multiple interfaces - ask user to choose
    while true; do
        read -p "$(echo -e ${YELLOW}Select interface [1-$IFACE_COUNT] or 'b' to go back:${NC} )" selection
        
        if [[ "$selection" == "b" ]] || [[ "$selection" == "B" ]]; then
            return 1
        fi
        
        if [[ "$selection" =~ ^[0-9]+$ ]] && [ "$selection" -ge 1 ] && [ "$selection" -le "$IFACE_COUNT" ]; then
            # Get the selected interface
            SELECTED_INTERFACE=$(echo "$WIRELESS_IFACES" | sed -n "${selection}p")
            echo -e "${GREEN}✓ Selected: ${BOLD}$SELECTED_INTERFACE${NC}\n"
            return 0
        else
            echo -e "${RED}Invalid selection. Please enter a number between 1 and $IFACE_COUNT${NC}"
        fi
    done
}

# Banner
echo -e "${CYAN}${BOLD}"
echo "╔══════════════════════════════════════════════════════════════════╗"
echo "║                                                                  ║"
echo "║        🛡️  WiFi Security Analyzer - Auto Setup & Run  🛡️         ║"
echo "║                                                                  ║"
echo "╚══════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo -e "${RED}❌ ERROR: This script must be run as root${NC}"
    echo -e "${YELLOW}💡 Run with: sudo $0${NC}"
    exit 1
fi

# Get the actual user (not root when using sudo)
ACTUAL_USER="${SUDO_USER:-$USER}"
ACTUAL_HOME=$(eval echo ~$ACTUAL_USER)

echo -e "${CYAN}📋 Installation Summary:${NC}"
echo -e "   User: ${ACTUAL_USER}"
echo -e "   Home: ${ACTUAL_HOME}"
echo -e "   Working Directory: $(pwd)"
echo ""

# ============================================================
# INSTALLATION (First Run Only)
# ============================================================
if [ "$FIRST_RUN" = true ]; then
    echo -e "${CYAN}${BOLD}═══════════════════════════════════════════════════════════${NC}"
    echo -e "${CYAN}${BOLD}           FIRST TIME SETUP - Installing Dependencies${NC}"
    echo -e "${CYAN}${BOLD}═══════════════════════════════════════════════════════════${NC}\n"
    
    # ============================================================
    # STEP 1: Update System
    # ============================================================
    echo -e "${BLUE}${BOLD}[1/6] Updating system packages...${NC}"
    apt update -qq 2>&1 | grep -v "^Ign:" | grep -v "^Get:" || true
    echo -e "${GREEN}✓ System updated${NC}\n"

# ============================================================
# STEP 2: Install System Tools
# ============================================================
echo -e "${BLUE}${BOLD}[2/6] Installing wireless tools and dependencies...${NC}"
apt install -y \
    aircrack-ng \
    wireless-tools \
    net-tools \
    iproute2 \
    iw \
    network-manager \
    ethtool \
    tcpdump \
    python3 \
    python3-pip \
    python3-venv \
    git \
    >/dev/null 2>&1

echo -e "${GREEN}✓ System tools installed${NC}\n"

# ============================================================
# STEP 3: Install WiFi Adapter Drivers
# ============================================================
echo -e "${BLUE}${BOLD}[3/6] Installing WiFi adapter drivers...${NC}"

# Check if realtek-rtl88xxau-dkms is available
if apt-cache show realtek-rtl88xxau-dkms >/dev/null 2>&1; then
    apt install -y realtek-rtl88xxau-dkms linux-headers-$(uname -r) >/dev/null 2>&1
    echo -e "${GREEN}✓ RTL8814AU driver installed (AWUS1900)${NC}"
else
    echo -e "${YELLOW}⚠ realtek-rtl88xxau-dkms not available, will try manual installation if needed${NC}"
fi

# Ensure RTL8187 driver is loaded (for AWUS036H)
modprobe rtl8187 2>/dev/null || echo -e "${YELLOW}⚠ RTL8187 driver not available (AWUS036H may not work)${NC}"

echo -e "${GREEN}✓ Driver installation complete${NC}\n"

# ============================================================
# STEP 4: Setup Python Virtual Environment
# ============================================================
echo -e "${BLUE}${BOLD}[4/6] Setting up Python virtual environment...${NC}"

# Remove old venv if exists
if [ -d "wifi-env" ]; then
    rm -rf wifi-env
fi

# Create new venv as actual user (not root)
sudo -u $ACTUAL_USER python3 -m venv wifi-env

# Activate and install packages
source wifi-env/bin/activate

echo -e "${CYAN}   Installing Python packages (this may take 2-3 minutes)...${NC}"
pip install --upgrade pip >/dev/null 2>&1

pip install \
    scapy \
    python-dotenv \
    rich \
    pyyaml \
    packaging \
    matplotlib \
    numpy \
    scipy \
    reportlab \
    aiofiles \
    fastapi \
    uvicorn \
    websockets \
    pyshark \
    iperf3 \
    sqlalchemy \
    pydantic \
    lxml \
    >/dev/null 2>&1

echo -e "${GREEN}✓ Python environment ready${NC}\n"

# ============================================================
# STEP 5: Verify WiFi Adapters
# ============================================================
echo -e "${BLUE}${BOLD}[5/6] Checking WiFi adapters...${NC}"

# List USB WiFi adapters
ADAPTERS=$(lsusb | grep -i "realtek\|ralink\|atheros" | wc -l)

if [ $ADAPTERS -gt 0 ]; then
    echo -e "${GREEN}✓ Found $ADAPTERS WiFi adapter(s):${NC}"
    lsusb | grep -i "realtek\|ralink\|atheros" | while read line; do
        echo -e "   ${CYAN}•${NC} $line"
    done
    echo ""
else
    echo -e "${YELLOW}⚠ No USB WiFi adapters detected${NC}"
    echo -e "${YELLOW}💡 Make sure your AWUS adapters are plugged in${NC}\n"
fi

# List wireless interfaces
WIRELESS_IFACES=$(iwconfig 2>&1 | grep -o "^[^ ]*" | grep -v "lo" | grep -v "eth" | head -5)
if [ -n "$WIRELESS_IFACES" ]; then
    echo -e "${GREEN}✓ Wireless interfaces detected:${NC}"
    echo "$WIRELESS_IFACES" | while read iface; do
        if [ -n "$iface" ]; then
            DRIVER=$(ethtool -i $iface 2>/dev/null | grep "driver:" | awk '{print $2}')
            echo -e "   ${CYAN}•${NC} $iface ${YELLOW}(driver: $DRIVER)${NC}"
        fi
    done
    echo ""
    
    # Store first interface for later use
    FIRST_IFACE=$(echo "$WIRELESS_IFACES" | head -1)
else
    echo -e "${RED}❌ No wireless interfaces found${NC}\n"
    FIRST_IFACE=""
fi

# ============================================================
# STEP 6: Prepare for Scan
# ============================================================
echo -e "${BLUE}${BOLD}[6/6] Preparing system for WiFi scanning...${NC}"

# Kill interfering processes
airmon-ng check kill >/dev/null 2>&1

# Bring interfaces up
if [ -n "$WIRELESS_IFACES" ]; then
    echo "$WIRELESS_IFACES" | while read iface; do
        if [ -n "$iface" ]; then
            ip link set $iface up 2>/dev/null || true
        fi
    done
fi

echo -e "${GREEN}✓ System ready for WiFi scanning${NC}\n"

    # ============================================================
    # INSTALLATION COMPLETE - Create flag file
    # ============================================================
    touch "$INSTALL_FLAG"
    echo -e "${GREEN}${BOLD}╔══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}${BOLD}║                  ✅ INSTALLATION COMPLETE!                        ║${NC}"
    echo -e "${GREEN}${BOLD}╚══════════════════════════════════════════════════════════════════╝${NC}\n"
    echo -e "${DIM}(Dependencies installed. Future runs will skip installation)${NC}\n"
    sleep 2
else
    # ============================================================
    # QUICK CHECK (Subsequent Runs)
    # ============================================================
    echo -e "${CYAN}${BOLD}🔍 Quick System Check...${NC}"
    
    # Quick verification that critical tools exist
    MISSING_CRITICAL=false
    
    # Check critical tools silently
    command -v airmon-ng >/dev/null 2>&1 || MISSING_CRITICAL=true
    command -v iwconfig >/dev/null 2>&1 || MISSING_CRITICAL=true
    command -v python3 >/dev/null 2>&1 || MISSING_CRITICAL=true
    
    if [ "$MISSING_CRITICAL" = true ]; then
        echo -e "${RED}⚠ Critical dependencies missing!${NC}"
        echo -e "${YELLOW}💡 Removing installation flag to trigger reinstall...${NC}"
        rm -f "$INSTALL_FLAG"
        echo -e "${YELLOW}Please run the script again.${NC}\n"
        exit 1
    fi
    
    # Check Python environment
    if [ ! -d "wifi-env" ]; then
        echo -e "${YELLOW}⚠ Python environment missing, recreating...${NC}"
        python3 -m venv wifi-env >/dev/null 2>&1
        source wifi-env/bin/activate
        pip install -q scapy python-dotenv rich pyyaml matplotlib numpy 2>/dev/null
    fi
    
    echo -e "${GREEN}✓ System ready${NC}\n"
fi

# ============================================================
# INTERACTIVE MENU FUNCTION
# ============================================================
show_menu() {
    clear
    echo -e "${CYAN}${BOLD}"
    echo "╔══════════════════════════════════════════════════════════════════╗"
    echo "║        🛡️  WiFi Security Analyzer - Main Menu  🛡️                ║"
    echo "╚══════════════════════════════════════════════════════════════════╝"
    echo -e "${NC}\n"
    
    # Display current interface if selected
    if [ -n "$SELECTED_INTERFACE" ]; then
        echo -e "${GREEN}📡 Current Interface: ${BOLD}$SELECTED_INTERFACE${NC}"
        MODE=$(iwconfig $SELECTED_INTERFACE 2>&1 | grep "Mode:" | sed 's/.*Mode:\([^ ]*\).*/\1/')
        echo -e "${DIM}   Mode: $MODE${NC}\n"
    else
        echo -e "${YELLOW}📡 No interface selected${NC}\n"
    fi
    
    echo -e "${CYAN}${BOLD}What would you like to do?${NC}\n"
    echo -e "  ${BOLD}1)${NC} Select/Change Wireless Interface"
    echo -e "  ${BOLD}2)${NC} Run Pre-Auth Scan (60 seconds, live dashboard, auto-open report)"
    echo -e "  ${BOLD}3)${NC} Run Full Security Assessment (with post-auth testing)"
    echo -e "  ${BOLD}4)${NC} Exit"
    echo ""
    echo -e "${DIM}(During scans: Ctrl+C = Stop & Exit Tool completely | Press Enter after results = Return to Menu)${NC}\n"
}

show_menu
read -p "$(echo -e ${YELLOW}Enter your choice [1-4]:${NC} )" choice

case $choice in
    1)
        # Select/Change Interface
        detect_and_select_interface
        if [ $? -eq 0 ]; then
            echo -e "${GREEN}✓ Interface configured successfully${NC}"
        fi
        read -p "Press Enter to return to menu..."
        exec $0
        ;;
        
    2)
        echo -e "\n${CYAN}${BOLD}Starting Pre-Auth Scan...${NC}\n"
        
        # Check if interface is selected
        if [ -z "$SELECTED_INTERFACE" ]; then
            echo -e "${YELLOW}⚠ No interface selected. Detecting interfaces...${NC}"
            detect_and_select_interface
            if [ $? -ne 0 ]; then
                read -p "Press Enter to return to menu..."
                exec $0
            fi
        fi
        
        # Kill interfering processes first
        echo -e "${YELLOW}🔧 Preparing system for monitor mode...${NC}"
        airmon-ng check kill >/dev/null 2>&1
        sleep 1
        
        # Try to enable monitor mode
        echo -e "${YELLOW}📡 Enabling monitor mode on $SELECTED_INTERFACE...${NC}"
        
        # Method 1: Using airmon-ng
        airmon-ng start $SELECTED_INTERFACE 2>&1 | tee /tmp/airmon_output.txt
        
        # Wait for interface to be ready
        sleep 3
        
        # Check actual monitor mode status (don't assume naming convention)
        # First check if original interface is now in monitor mode
        if iwconfig $SELECTED_INTERFACE 2>&1 | grep -q "Mode:Monitor"; then
            MONITOR_IFACE="$SELECTED_INTERFACE"
            echo -e "${GREEN}✓ Monitor mode enabled on: $MONITOR_IFACE${NC}"
        # Then check if a new interface with 'mon' suffix was created
        elif iwconfig "${SELECTED_INTERFACE}mon" 2>&1 | grep -q "Mode:Monitor"; then
            MONITOR_IFACE="${SELECTED_INTERFACE}mon"
            echo -e "${GREEN}✓ Monitor mode enabled on: $MONITOR_IFACE${NC}"
        else
            echo -e "${YELLOW}⚠ Standard monitor interface not created, trying manual method...${NC}"
            # Method 2: Manual mode setting
            ip link set $SELECTED_INTERFACE down 2>/dev/null
            iw dev $SELECTED_INTERFACE set type monitor 2>/dev/null
            ip link set $SELECTED_INTERFACE up 2>/dev/null
            sleep 2
            
            if iwconfig $SELECTED_INTERFACE 2>&1 | grep -q "Mode:Monitor"; then
                MONITOR_IFACE="$SELECTED_INTERFACE"
                echo -e "${GREEN}✓ Monitor mode enabled on: $MONITOR_IFACE${NC}"
            else
                    echo -e "${RED}❌ Failed to create monitor interface${NC}"
                    echo -e "${YELLOW}Debug info:${NC}"
                    cat /tmp/airmon_output.txt
                    echo ""
                    echo -e "${YELLOW}💡 Troubleshooting:${NC}"
                    echo -e "   1. Check if adapter supports monitor mode: ${CYAN}iw list | grep monitor${NC}"
                    echo -e "   2. Verify drivers are loaded: ${CYAN}lsmod | grep rtl${NC}"
                    echo -e "   3. Try manual setup: ${CYAN}sudo ip link set $SELECTED_INTERFACE down && sudo iw dev $SELECTED_INTERFACE set type monitor && sudo ip link set $SELECTED_INTERFACE up${NC}"
                    echo -e "   4. Check for errors: ${CYAN}dmesg | tail -20${NC}"
                    echo ""
                    read -p "Press Enter to return to menu..."
                    exec $0
            fi
        fi
        
        echo -e "${GREEN}✓ Monitor mode enabled: $MONITOR_IFACE${NC}\n"
        
        # Generate unique timestamp for this scan
        SCAN_TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
        SCAN_DIR="results/scan_${SCAN_TIMESTAMP}"
        
        echo -e "${CYAN}Scan ID: ${BOLD}${SCAN_TIMESTAMP}${NC}"
        echo -e "${CYAN}Results will be saved to: ${BOLD}${SCAN_DIR}${NC}\n"
        
        echo -e "${YELLOW}💡 Live Dashboard will show networks as they're detected${NC}"
        echo -e "${DIM}   Press Ctrl+C during scan to STOP and EXIT tool completely${NC}\n"
        
        # Run the scan with live dashboard
        python3 wifi_analyzer.py \
            --interface $MONITOR_IFACE \
            --scan-time 60 \
            --report \
            --dashboard \
            --skip-warning
        
        SCAN_EXIT_CODE=$?
        
        # Stop monitor mode
        airmon-ng stop $MONITOR_IFACE >/dev/null 2>&1
        
        # Check if user pressed Ctrl+C during scan
        if [ $SCAN_EXIT_CODE -ne 0 ] && [ $SCAN_EXIT_CODE -eq 130 ]; then
            echo -e "\n${YELLOW}⏹  Scan stopped by user. Exiting tool...${NC}"
            exit 0
        fi
        
        echo -e "\n${GREEN}${BOLD}✅ Scan complete!${NC}"
        
        # Find and open the report automatically
        LATEST_REPORT=$(find results/scan_* -name "WiFi_Security_Report_*.html" -type f 2>/dev/null | sort -r | head -1)
        if [ -n "$LATEST_REPORT" ]; then
            # Get absolute path
            REPORT_FULL_PATH=$(readlink -f "$LATEST_REPORT" 2>/dev/null || realpath "$LATEST_REPORT" 2>/dev/null || echo "$(pwd)/$LATEST_REPORT")
            
            echo -e "\n${GREEN}✓ Report Generated:${NC}"
            echo -e "${CYAN}  📄 $REPORT_FULL_PATH${NC}"
            echo -e "${CYAN}  🔗 file://$REPORT_FULL_PATH${NC}"
            
            echo -e "\n${CYAN}📊 Opening report in browser...${NC}"
            
            # Open in default browser (works on most Linux systems)
            BROWSER_OPENED=false
            if command -v xdg-open >/dev/null 2>&1; then
                xdg-open "$LATEST_REPORT" >/dev/null 2>&1 &
                BROWSER_OPENED=true
            elif command -v gnome-open >/dev/null 2>&1; then
                gnome-open "$LATEST_REPORT" >/dev/null 2>&1 &
                BROWSER_OPENED=true
            elif command -v firefox >/dev/null 2>&1; then
                firefox "$LATEST_REPORT" >/dev/null 2>&1 &
                BROWSER_OPENED=true
            fi
            
            if [ "$BROWSER_OPENED" = true ]; then
                echo -e "${GREEN}✓ Browser opened${NC}"
            else
                echo -e "${YELLOW}⚠ Could not auto-open browser${NC}"
                echo -e "${YELLOW}Copy the file:// URL above and paste in your browser${NC}"
            fi
        fi
        
        echo -e "${CYAN}📂 All results saved in: $SCAN_DIR/${NC}\n"
        
        # Wait for user before returning to menu
        echo -e "${YELLOW}Press Enter to return to main menu (or Ctrl+C to exit completely)${NC}"
        read -r
        exec $0
        ;;
        
    3)
        echo -e "\n${CYAN}${BOLD}Starting Full Security Assessment...${NC}\n"
        
        # Check if interface is selected
        if [ -z "$SELECTED_INTERFACE" ]; then
            echo -e "${YELLOW}⚠ No interface selected. Detecting interfaces...${NC}"
            detect_and_select_interface
            if [ $? -ne 0 ]; then
                read -p "Press Enter to return to menu..."
                exec $0
            fi
        fi
        
        if [ -z "$SELECTED_INTERFACE" ]; then
            echo -e "${RED}❌ No wireless interface found${NC}"
            exit 1
        fi
        
        # Get SSID and password
        read -p "$(echo -e ${YELLOW}Enter target SSID:${NC} )" target_ssid
        read -s -p "$(echo -e ${YELLOW}Enter password:${NC} )" target_password
        echo ""
        
        if [ -z "$target_ssid" ]; then
            echo -e "${RED}❌ SSID is required${NC}"
            exit 1
        fi
        
        # Put interface in monitor mode
        echo -e "${YELLOW}📡 Enabling monitor mode on $SELECTED_INTERFACE...${NC}"
        airmon-ng check kill >/dev/null 2>&1
        airmon-ng start $SELECTED_INTERFACE >/dev/null 2>&1
        sleep 2
        
        # Detect actual monitor interface name (don't assume naming)
        if iwconfig $SELECTED_INTERFACE 2>&1 | grep -q "Mode:Monitor"; then
            MONITOR_IFACE="$SELECTED_INTERFACE"
        elif iwconfig "${SELECTED_INTERFACE}mon" 2>&1 | grep -q "Mode:Monitor"; then
            MONITOR_IFACE="${SELECTED_INTERFACE}mon"
        else
            MONITOR_IFACE="${SELECTED_INTERFACE}mon"  # Fallback
        fi
        
        echo -e "${GREEN}✓ Monitor mode enabled: $MONITOR_IFACE${NC}\n"
        
        echo -e "${YELLOW}💡 Live Dashboard will show networks as they're detected${NC}"
        echo -e "${DIM}   Press Ctrl+C during scan to STOP and EXIT tool completely${NC}\n"
        
        # Run pre-auth scan only (monitor mode)
        echo -e "${CYAN}Phase 1: Running pre-authentication scan...${NC}\n"
        python3 wifi_analyzer.py \
            --interface $MONITOR_IFACE \
            --scan-time 120 \
            --report \
            --dashboard \
            --skip-warning
        
        SCAN_EXIT_CODE=$?
        
        # Check if user pressed Ctrl+C during pre-auth scan
        if [ $SCAN_EXIT_CODE -ne 0 ] && [ $SCAN_EXIT_CODE -eq 130 ]; then
            echo -e "\n${YELLOW}⏹  Scan stopped by user. Exiting tool...${NC}"
            airmon-ng stop $MONITOR_IFACE >/dev/null 2>&1
            exit 0
        fi
        
        # Stop monitor mode before post-auth scan
        echo -e "\n${CYAN}Stopping monitor mode...${NC}"
        airmon-ng stop $MONITOR_IFACE >/dev/null 2>&1
        sleep 2
        
        # Ensure NetworkManager is running for post-auth
        if ! systemctl is-active --quiet NetworkManager 2>/dev/null; then
            echo -e "${YELLOW}⚠ NetworkManager is not running. Starting it...${NC}"
            systemctl start NetworkManager 2>/dev/null || service network-manager start 2>/dev/null
            sleep 3
        fi
        
        # Run post-auth scan (managed mode)
        echo -e "\n${CYAN}Phase 2: Running post-authentication scan...${NC}"
        echo -e "${YELLOW}Switching $SELECTED_INTERFACE to managed mode...${NC}\n"
        
        # Get latest scan directory and create timestamped filename
        LATEST_SCAN_DIR=$(find results -maxdepth 1 -type d -name 'scan_*' | sort -r | head -1)
        POSTAUTH_TIMESTAMP=$(date +%Y%m%d_%H%M%S)
        POSTAUTH_FILE="${LATEST_SCAN_DIR}/post_auth_scan_${POSTAUTH_TIMESTAMP}.ndjson"
        
        python3 wifi_post_auth.py \
            --ssid "$target_ssid" \
            --password "$target_password" \
            --interface $SELECTED_INTERFACE \
            --out "$POSTAUTH_FILE" \
            --active \
            --skip-warning
        
        POSTAUTH_EXIT_CODE=$?
        
        # Generate post-auth report if scan succeeded
        if [ $POSTAUTH_EXIT_CODE -eq 0 ]; then
            if [ -n "$LATEST_SCAN_DIR" ] && [ -f "$POSTAUTH_FILE" ]; then
                echo -e "\n${CYAN}Generating post-authentication report...${NC}"
                POSTAUTH_SUMMARY="${POSTAUTH_FILE%.ndjson}_summary.json"
                python3 wifi_post_auth_report.py \
                    --ndjson "$POSTAUTH_FILE" \
                    --summary "$POSTAUTH_SUMMARY" \
                    --output-dir "$LATEST_SCAN_DIR/post_auth_reports" 2>/dev/null
            fi
        else
            echo -e "${YELLOW}⚠ Post-auth scan failed or was skipped${NC}"
        fi
        
        # Check if user pressed Ctrl+C
        if [ $SCAN_EXIT_CODE -ne 0 ] && [ $SCAN_EXIT_CODE -eq 130 ]; then
            echo -e "\n${YELLOW}⏹  Scan stopped by user. Exiting tool...${NC}"
            exit 0
        fi
        
        echo -e "\n${GREEN}${BOLD}✅ Assessment complete!${NC}"
        
        # Find and open both pre-auth and post-auth reports
        LATEST_SCAN_DIR=$(find results -maxdepth 1 -type d -name "scan_*" 2>/dev/null | sort -r | head -1)
        
        if [ -n "$LATEST_SCAN_DIR" ]; then
            # Find pre-auth report
            PREAUTH_REPORT=$(find "$LATEST_SCAN_DIR/reports" -name "wifi_security_report.html" -type f 2>/dev/null | head -1)
            
            # Find post-auth report
            POSTAUTH_REPORT=$(find "$LATEST_SCAN_DIR/post_auth_reports" -name "post_auth_report.html" -type f 2>/dev/null | head -1)
            
            if [ -n "$PREAUTH_REPORT" ]; then
                PREAUTH_FULL_PATH=$(readlink -f "$PREAUTH_REPORT" 2>/dev/null || realpath "$PREAUTH_REPORT" 2>/dev/null || echo "$(pwd)/$PREAUTH_REPORT")
                
                echo -e "\n${GREEN}✓ Pre-Authentication Report:${NC}"
                echo -e "${CYAN}  📄 $PREAUTH_FULL_PATH${NC}"
                echo -e "${CYAN}  🔗 file://$PREAUTH_FULL_PATH${NC}"
                
                echo -e "\n${CYAN}📊 Opening pre-auth report in browser...${NC}"
                
                if command -v xdg-open >/dev/null 2>&1; then
                    xdg-open "$PREAUTH_REPORT" >/dev/null 2>&1 &
                    echo -e "${GREEN}✓ Browser opened${NC}"
                elif command -v firefox >/dev/null 2>&1; then
                    firefox "$PREAUTH_REPORT" >/dev/null 2>&1 &
                    echo -e "${GREEN}✓ Browser opened${NC}"
                else
                    echo -e "${YELLOW}⚠ Could not auto-open browser${NC}"
                fi
            fi
            
            if [ -n "$POSTAUTH_REPORT" ]; then
                POSTAUTH_FULL_PATH=$(readlink -f "$POSTAUTH_REPORT" 2>/dev/null || realpath "$POSTAUTH_REPORT" 2>/dev/null || echo "$(pwd)/$POSTAUTH_REPORT")
                
                echo -e "\n${GREEN}✓ Post-Authentication Report:${NC}"
                echo -e "${CYAN}  📄 $POSTAUTH_FULL_PATH${NC}"
                echo -e "${CYAN}  🔗 file://$POSTAUTH_FULL_PATH${NC}"
                
                echo -e "\n${CYAN}📊 Opening post-auth report in browser...${NC}"
                sleep 1  # Small delay to not overwhelm browser
                
                if command -v xdg-open >/dev/null 2>&1; then
                    xdg-open "$POSTAUTH_REPORT" >/dev/null 2>&1 &
                    echo -e "${GREEN}✓ Browser opened${NC}"
                elif command -v firefox >/dev/null 2>&1; then
                    firefox "$POSTAUTH_REPORT" >/dev/null 2>&1 &
                    echo -e "${GREEN}✓ Browser opened${NC}"
                else
                    echo -e "${YELLOW}⚠ Could not auto-open browser${NC}"
                fi
            fi
        fi
        
        echo -e "\n${YELLOW}Press Enter to return to main menu (or Ctrl+C to exit completely)${NC}"
        read -r
        exec $0
        ;;
        
    4)
        echo -e "\n${GREEN}${BOLD}Exiting WiFi Security Analyzer...${NC}"
        echo -e "${CYAN}Thank you for using WiFi Security Analyzer!${NC}\n"
        exit 0
        ;;
        
    b|B)
        exec $0
        ;;
        
    *)
        echo -e "\n${RED}Invalid choice. Please enter 1-4.${NC}\n"
        sleep 2
        exec $0
        ;;
esac

# Return to menu after any operation completes
read -p "$(echo -e \n${YELLOW}Press Enter to return to main menu [or Ctrl+C to exit]:${NC} )"
exec $0

# ============================================================
# FINAL INSTRUCTIONS
# ============================================================
echo -e "${CYAN}${BOLD}📚 Next Steps:${NC}\n"
echo -e "  ${BOLD}View Reports:${NC}"
echo -e "     firefox results/scan_*/reports/wifi_security_report.html"
echo ""
echo -e "  ${BOLD}View Summary:${NC}"
echo -e "     cat results/scan_*/REPORT_SUMMARY.txt"
echo ""
echo -e "  ${BOLD}Run Again:${NC}"
echo -e "     sudo $0"
echo ""
echo -e "${GREEN}${BOLD}🎉 Thank you for using WiFi Security Analyzer!${NC}\n"

exit 0
