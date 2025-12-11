#!/usr/bin/env python3
# ============================================================
# WiFi Security Analyzer - Post-Authentication Scanner
# Author: Group D - WiFi Security Analyzer Team
# Educational Purpose: Network Security Assessment
# ============================================================
# ⚠️ LEGAL DISCLAIMER ⚠️
# This tool is designed for EDUCATIONAL PURPOSES ONLY.
# Only use this tool on networks you own or have explicit
# written permission to test. Unauthorized network scanning
# and penetration testing is illegal and unethical.
# The authors assume NO responsibility for misuse.
# ============================================================

import json
import time
import argparse
import os
import sys
import subprocess
import re
import socket
import ipaddress
import getpass
from datetime import datetime
import threading
from pathlib import Path
from collections import defaultdict
from scapy.all import ARP, Ether, srp, IP, TCP, UDP, ICMP, sr1

# ============================================================
# COLORS FOR TERMINAL OUTPUT
# ============================================================
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'

# ============================================================
# LEGAL WARNING
# ============================================================
def show_legal_warning():
    """Display legal disclaimer and get user consent"""
    warning = f"""
{Colors.RED}{Colors.BOLD}╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║                    ⚠️  LEGAL WARNING ⚠️                          ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝{Colors.ENDC}

{Colors.YELLOW}This tool performs active network scanning and security testing.{Colors.ENDC}

{Colors.BOLD}IMPORTANT LEGAL NOTICE:{Colors.ENDC}
  • This tool is for {Colors.CYAN}EDUCATIONAL PURPOSES{Colors.ENDC} only
  • Only scan networks you {Colors.GREEN}OWN{Colors.ENDC} or have {Colors.GREEN}WRITTEN PERMISSION{Colors.ENDC} to test
  • Unauthorized network scanning may be {Colors.RED}ILLEGAL{Colors.ENDC} in your jurisdiction
  • The authors are {Colors.RED}NOT RESPONSIBLE{Colors.ENDC} for any misuse

{Colors.BOLD}By continuing, you acknowledge:{Colors.ENDC}
  ✓ You have authorization to scan this network
  ✓ You understand the legal implications
  ✓ You accept full responsibility for your actions

"""
    print(warning)
    response = input(f"{Colors.BOLD}Do you have authorization to scan this network? (yes/no): {Colors.ENDC}").strip().lower()
    if response not in ['yes', 'y']:
        print(f"\n{Colors.RED}❌ Authorization not confirmed. Exiting.{Colors.ENDC}\n")
        sys.exit(0)
    print(f"\n{Colors.GREEN}✓ Authorization confirmed. Proceeding...{Colors.ENDC}\n")

# ============================================================
# ARGUMENT PARSER
# ============================================================
parser = argparse.ArgumentParser(
    description=f"{Colors.BOLD}{Colors.CYAN}WiFi Security Analyzer - Post-Authentication Scanner{Colors.ENDC}",
    formatter_class=argparse.RawDescriptionHelpFormatter,
    epilog=f"""
{Colors.YELLOW}Examples:{Colors.ENDC}
  sudo python3 wifi_post_auth.py --ssid MyNetwork --password MyPassword
  sudo python3 wifi_post_auth.py --ssid TestLab --password lab123 --interface wlan0
  sudo python3 wifi_post_auth.py --ssid HomeWiFi --password pass123 --active

{Colors.RED}WARNING:{Colors.ENDC} Requires authorization and root privileges
    """
)
parser.add_argument("--ssid", required=True, help="Target network SSID")
parser.add_argument("--password", help="Network password (WPA/WPA2/WPA3). If omitted, you will be prompted securely")
parser.add_argument("--password-file", help="Path to file containing the WiFi password (first line used)")
parser.add_argument("--interface", default="wlan0", help="Wireless interface (managed mode, default: wlan0)")
parser.add_argument("--out", default="post_auth_scan.ndjson", help="Output NDJSON file (one device per line)")
parser.add_argument("--active", action="store_true", help="Enable active scanning (port scans)")
parser.add_argument("--timeout", type=int, default=300, help="Scan timeout in seconds (default: 300)")
parser.add_argument("--skip-warning", action="store_true", help="Skip legal warning (use responsibly)")

args = parser.parse_args()

# ============================================================
# PASSWORD HANDLING
# ============================================================
def resolve_password():
    """Resolve WiFi password from CLI arg, file, or prompt (no echo)."""
    if args.password:
        return args.password
    if args.password_file:
        try:
            with open(args.password_file, "r", encoding="utf-8") as f:
                line = f.readline().strip()
                if line:
                    return line
        except Exception as exc:
            print(f"{Colors.RED}❌ Failed to read password file: {exc}{Colors.ENDC}")
            sys.exit(1)
    # Prompt securely
    pw = getpass.getpass(prompt=f"{Colors.BOLD}Enter WiFi password for {args.ssid}: {Colors.ENDC}")
    if not pw:
        print(f"{Colors.RED}❌ Password is required to proceed{Colors.ENDC}")
        sys.exit(1)
    return pw

# ============================================================
# GLOBAL STATE
# ============================================================
scan_results = {
    "timestamp": datetime.now().isoformat(),
    "ssid": args.ssid,
    "interface": args.interface,
    "connection_info": {},
    "network_info": {},
    "gateway_info": {},
    "devices": [],
    "services": [],
    "vulnerabilities": [],
    "dns_info": {},
    "dhcp_info": {},
    "recommendations": []
}

# ============================================================
# NETWORK CONNECTION UTILITIES
# ============================================================
def connect_to_network(ssid, password, interface):
    """Connect to WiFi network using nmcli or wpa_supplicant"""
    print(f"{Colors.CYAN}📡 Connecting to network: {Colors.BOLD}{ssid}{Colors.ENDC}")
    
    # Try NetworkManager (nmcli) first
    try:
        result = subprocess.run(
            ["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"],
            capture_output=True, text=True, timeout=10
        )
        
        # Check if already connected
        for line in result.stdout.strip().split('\n'):
            if line.startswith('yes:') and ssid in line:
                print(f"{Colors.GREEN}✓ Already connected to {ssid}{Colors.ENDC}")
                return True
        
        # Try to connect with nmcli
        print(f"{Colors.YELLOW}⏳ Attempting connection with NetworkManager...{Colors.ENDC}")
        result = subprocess.run(
            ["nmcli", "dev", "wifi", "connect", ssid, "password", password, "ifname", interface],
            capture_output=True, text=True, timeout=30
        )
        
        if result.returncode == 0:
            print(f"{Colors.GREEN}✓ Successfully connected to {ssid}{Colors.ENDC}")
            time.sleep(5)  # Wait for DHCP
            
            # Verify connection
            verify = subprocess.run(
                ["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"],
                capture_output=True, text=True, timeout=10
            )
            for line in verify.stdout.strip().split('\n'):
                if line.startswith('yes:') and ssid in line:
                    return True
            
            print(f"{Colors.RED}❌ Connection reported success but not actually connected to {ssid}{Colors.ENDC}")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
        print(f"{Colors.YELLOW}⚠ NetworkManager unavailable, trying wpa_supplicant...{Colors.ENDC}")
    
    # Fallback to wpa_supplicant
    try:
        # Kill any existing wpa_supplicant processes on this interface
        subprocess.run(["killall", "wpa_supplicant"], capture_output=True)
        time.sleep(1)
        
        # Create wpa_supplicant config
        config_content = f"""
network={{
    ssid="{ssid}"
    psk="{password}"
    key_mgmt=WPA-PSK
}}
"""
        config_file = f"/tmp/wpa_supplicant_{interface}.conf"
        with open(config_file, 'w') as f:
            f.write(config_content)
        
        print(f"{Colors.YELLOW}⏳ Connecting with wpa_supplicant...{Colors.ENDC}")
        
        # Start wpa_supplicant
        with open('/dev/null', 'w') as devnull:
            subprocess.Popen(
                ["wpa_supplicant", "-B", "-i", interface, "-c", config_file],
                stdout=devnull,
                stderr=devnull
            )
        time.sleep(5)
        
        # Get DHCP lease - try multiple DHCP clients
        print(f"{Colors.YELLOW}⏳ Obtaining IP address...{Colors.ENDC}")
        dhcp_success = False
        
        # Try dhclient first (Debian/Ubuntu/Kali)
        try:
            result = subprocess.run(
                ["dhclient", "-v", interface],
                capture_output=True,
                text=True,
                timeout=15
            )
            if result.returncode == 0 or "bound to" in result.stdout:
                dhcp_success = True
        except FileNotFoundError:
            pass  # dhclient not available
        except subprocess.TimeoutExpired:
            pass  # Try next method
        
        # Try dhcpcd if dhclient failed (Arch/Manjaro)
        if not dhcp_success:
            try:
                result = subprocess.run(
                    ["dhcpcd", interface],
                    capture_output=True,
                    text=True,
                    timeout=15
                )
                if result.returncode == 0:
                    dhcp_success = True
            except FileNotFoundError:
                pass
            except subprocess.TimeoutExpired:
                pass
        
        # Try udhcpc if others failed (Busybox/embedded)
        if not dhcp_success:
            try:
                result = subprocess.run(
                    ["udhcpc", "-i", interface],
                    capture_output=True,
                    text=True,
                    timeout=15
                )
                if result.returncode == 0:
                    dhcp_success = True
            except FileNotFoundError:
                pass
            except subprocess.TimeoutExpired:
                pass
        
        time.sleep(3)
        
        # Verify connection by checking SSID
        try:
            result = subprocess.run(
                ["iwconfig", interface],
                capture_output=True,
                text=True
            )
            if ssid not in result.stdout:
                print(f"{Colors.RED}❌ Not connected to {ssid}{Colors.ENDC}")
                return False
        except:
            pass
        
        # Verify IP address (not link-local)
        result = subprocess.run(
            ["ip", "addr", "show", interface],
            capture_output=True,
            text=True
        )
        
        if "inet " in result.stdout:
            # Extract IP to verify it's not link-local (169.254.x.x)
            import re
            ip_match = re.search(r'inet (\d+\.\d+\.\d+\.\d+)', result.stdout)
            if ip_match:
                ip = ip_match.group(1)
                if ip.startswith('169.254.'):
                    print(f"{Colors.RED}❌ Only link-local address obtained (no DHCP){Colors.ENDC}")
                    return False
            print(f"{Colors.GREEN}✓ Successfully connected to {ssid}{Colors.ENDC}")
            return True
        else:
            print(f"{Colors.RED}❌ Failed to obtain IP address{Colors.ENDC}")
            print(f"{Colors.YELLOW}💡 Try: sudo dhclient {interface} OR sudo dhcpcd {interface}{Colors.ENDC}")
            return False
            
    except Exception as e:
        print(f"{Colors.RED}❌ Connection error: {e}{Colors.ENDC}")
        print(f"{Colors.YELLOW}💡 Make sure NetworkManager is running: systemctl start NetworkManager{Colors.ENDC}")
        return False

def get_connection_info(interface):
    """Get current connection information"""
    print(f"\n{Colors.CYAN}🔍 Gathering connection information...{Colors.ENDC}")
    
    info = {
        "ip_address": None,
        "netmask": None,
        "gateway": None,
        "dns_servers": [],
        "mac_address": None
    }
    
    try:
        # Get IP address, netmask
        result = subprocess.run(["ip", "addr", "show", interface], capture_output=True, text=True)
        ip_match = re.search(r'inet (\d+\.\d+\.\d+\.\d+)/(\d+)', result.stdout)
        if ip_match:
            info["ip_address"] = ip_match.group(1)
            cidr = int(ip_match.group(2))
            info["netmask"] = str(ipaddress.IPv4Network(f"0.0.0.0/{cidr}", strict=False).netmask)
        
        # Get MAC address
        mac_match = re.search(r'link/ether ([0-9a-f:]+)', result.stdout)
        if mac_match:
            info["mac_address"] = mac_match.group(1)
        
        # Get gateway
        result = subprocess.run(["ip", "route", "show", "default"], capture_output=True, text=True)
        gw_match = re.search(r'default via (\d+\.\d+\.\d+\.\d+)', result.stdout)
        if gw_match:
            info["gateway"] = gw_match.group(1)
        
        # Get DNS servers
        if os.path.exists("/etc/resolv.conf"):
            with open("/etc/resolv.conf", "r") as f:
                for line in f:
                    if line.startswith("nameserver"):
                        dns = line.split()[1]
                        info["dns_servers"].append(dns)
        
        print(f"{Colors.GREEN}  ✓ IP Address: {info['ip_address']}{Colors.ENDC}")
        print(f"{Colors.GREEN}  ✓ Gateway: {info['gateway']}{Colors.ENDC}")
        print(f"{Colors.GREEN}  ✓ DNS: {', '.join(info['dns_servers'])}{Colors.ENDC}")
        
    except Exception as e:
        print(f"{Colors.RED}  ❌ Error gathering connection info: {e}{Colors.ENDC}")
    
    return info

# ============================================================
# NETWORK DISCOVERY
# ============================================================
def discover_devices(network_cidr, timeout=5):
    """Discover active devices on the network using nmap"""
    print(f"\n{Colors.CYAN}🔍 Discovering devices on network: {network_cidr}{Colors.ENDC}")
    
    devices = []
    
    try:
        # Use nmap for host discovery (no OS detection here - will do per-device later)
        print(f"{Colors.YELLOW}  ⏳ Running nmap host discovery...{Colors.ENDC}")
        
        # -sn: Ping scan only (no port scan), -T4: Faster timing
        # OS detection (-O) requires port scanning, so we do it per-device in active scan
        nmap_cmd = ["nmap", "-sn", "-T4", network_cidr]
        result = subprocess.run(nmap_cmd, capture_output=True, text=True)
        
        if result.returncode != 0 or not result.stdout or "0 hosts up" in result.stdout:
            print(f"{Colors.YELLOW}  ⚠ nmap discovery found no hosts, trying ARP...{Colors.ENDC}")
            # Fallback 1: Try ARP scan with scapy
            print(f"{Colors.YELLOW}  ⏳ Trying ARP scan...{Colors.ENDC}")
            try:
                arp = ARP(pdst=network_cidr)
                ether = Ether(dst="ff:ff:ff:ff:ff:ff")
                packet = ether/arp
                arp_result = srp(packet, timeout=timeout, verbose=0)[0]
                
                if arp_result:
                    for sent, received in arp_result:
                        ip = received.psrc
                        mac = received.hwsrc
                        vendor = get_vendor(mac)
                        hostname = get_hostname(ip)
                        os_type = detect_os_from_ttl(ip)
                        
                        devices.append({
                            "ip": ip,
                            "mac": mac,
                            "vendor": vendor,
                            "hostname": hostname,
                            "os": os_type,
                            "device_type": "Unknown",
                            "open_ports": [],
                            "services": {}
                        })
                        
                        vendor_str = f" ({vendor})" if vendor != "Unknown Vendor" else ""
                        hostname_str = f" - {hostname}" if hostname != "Unknown" else ""
                        os_str = f" [{os_type}]" if os_type != "Unknown" else ""
                        print(f"  {Colors.CYAN}📱 {ip:15s} {Colors.DIM}{mac}{Colors.ENDC}{vendor_str}{hostname_str}{Colors.YELLOW}{os_str}{Colors.ENDC}")
                    
                    print(f"{Colors.GREEN}  ✓ ARP scan successful{Colors.ENDC}")
                else:
                    raise Exception("No ARP responses")
                    
            except Exception as arp_error:
                print(f"{Colors.YELLOW}  ⚠ ARP scan failed: {arp_error}{Colors.ENDC}")
                
                # Fallback 2: Basic ping sweep using arp-scan or fping
                print(f"{Colors.YELLOW}  ⏳ Trying arp-scan...{Colors.ENDC}")
                try:
                    arpscan_result = subprocess.run(
                        ["arp-scan", "--interface", "wlan0", "--localnet"],
                        capture_output=True, text=True
                    )
                    
                    if arpscan_result.returncode == 0:
                        for line in arpscan_result.stdout.split('\n'):
                            # Parse arp-scan output: IP    MAC    Vendor
                            parts = line.split('\t')
                            if len(parts) >= 2 and re.match(r'\d+\.\d+\.\d+\.\d+', parts[0]):
                                ip = parts[0].strip()
                                mac = parts[1].strip() if len(parts) > 1 else "Unknown"
                                vendor = parts[2].strip() if len(parts) > 2 else get_vendor(mac)
                                
                                devices.append({
                                    "ip": ip,
                                    "mac": mac,
                                    "vendor": vendor,
                                    "hostname": get_hostname(ip),
                                    "os": detect_os_from_ttl(ip),
                                    "device_type": "Unknown",
                                    "open_ports": [],
                                    "services": {}
                                })
                        print(f"{Colors.GREEN}  ✓ arp-scan successful{Colors.ENDC}")
                    else:
                        raise Exception("arp-scan failed")
                        
                except Exception as arpscan_error:
                    print(f"{Colors.RED}  ❌ All discovery methods failed{Colors.ENDC}")
                    print(f"{Colors.YELLOW}  💡 Try installing: sudo apt-get install nmap arp-scan{Colors.ENDC}")
                    return devices
        else:
            # Parse nmap output
            current_ip = None
            current_mac = None
            
            for line in result.stdout.split('\n'):
                # Extract IP addresses
                if "Nmap scan report for" in line:
                    ip_match = re.search(r'(\d+\.\d+\.\d+\.\d+)', line)
                    if ip_match:
                        current_ip = ip_match.group(1)
                
                # Extract MAC addresses and vendor
                elif "MAC Address:" in line and current_ip:
                    mac_match = re.search(r'([0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2})', line)
                    if mac_match:
                        current_mac = mac_match.group(1)
                        vendor_match = re.search(r'\(([^)]+)\)', line)
                        vendor = vendor_match.group(1) if vendor_match else get_vendor(current_mac)
                        
                        hostname = get_hostname(current_ip)
                        os_type = detect_os_from_ttl(current_ip)
                        
                        device = {
                            "ip": current_ip,
                            "mac": current_mac,
                            "vendor": vendor,
                            "hostname": hostname,
                            "os": os_type,
                            "device_type": "Unknown",
                            "open_ports": [],
                            "services": {}
                        }
                        devices.append(device)
                        
                        vendor_str = f" ({vendor})" if vendor and vendor != "Unknown Vendor" else ""
                        hostname_str = f" - {hostname}" if hostname and hostname != "Unknown" else ""
                        os_str = f" [{os_type}]" if os_type and os_type != "Unknown" else ""
                        print(f"  {Colors.CYAN}📱 {current_ip:15s} {Colors.DIM}{current_mac}{Colors.ENDC}{vendor_str}{hostname_str}{Colors.YELLOW}{os_str}{Colors.ENDC}")
                        
                        current_ip = None
                        current_mac = None
                
                # Handle devices without MAC (local machine)
                elif "Host is up" in line and current_ip and not current_mac:
                    hostname = get_hostname(current_ip)
                    os_type = detect_os_from_ttl(current_ip)
                    
                    device = {
                        "ip": current_ip,
                        "mac": "N/A (Local)",
                        "vendor": "Local Machine",
                        "hostname": hostname,
                        "os": os_type,
                        "device_type": "Computer",
                        "open_ports": [],
                        "services": {}
                    }
                    devices.append(device)
                    print(f"  {Colors.CYAN}📱 {current_ip:15s} {Colors.DIM}Local Machine{Colors.ENDC} [{os_type}]")
                    current_ip = None
        
        print(f"\n{Colors.GREEN}  ✓ Found {len(devices)} active device(s){Colors.ENDC}\n")
    
    except subprocess.TimeoutExpired:
        print(f"{Colors.RED}  ❌ nmap scan timeout{Colors.ENDC}")
    except FileNotFoundError:
        print(f"{Colors.RED}  ❌ nmap not installed. Install with: sudo apt-get install nmap{Colors.ENDC}")
    except Exception as e:
        print(f"{Colors.RED}  ❌ Device discovery error: {e}{Colors.ENDC}")
        import traceback
        traceback.print_exc()
    
    # Deduplicate devices by IP address
    seen_ips = set()
    unique_devices = []
    for device in devices:
        if device["ip"] not in seen_ips:
            seen_ips.add(device["ip"])
            unique_devices.append(device)
        else:
            print(f"{Colors.YELLOW}  ⚠ Skipping duplicate IP: {device['ip']}{Colors.ENDC}")
    
    return unique_devices

def sniff_http_traffic(interface, duration=30):
    """Sniff HTTP traffic for a limited duration"""
    print(f"\n{Colors.CYAN}🔎 Sniffing HTTP traffic for {duration} seconds...{Colors.ENDC}")
    
    http_traffic = []
    packet_count = 0
    
    def packet_handler(packet):
        nonlocal packet_count
        packet_count += 1
        
        try:
            if packet.haslayer(TCP) and packet.haslayer("Raw"):
                load = packet["Raw"].load.decode('utf-8', errors='ignore')
                
                # Check for HTTP requests
                if load.startswith(("GET ", "POST ", "PUT ", "DELETE ", "HEAD ")):
                    lines = load.split('\r\n')
                    method_line = lines[0]
                    headers = {}
                    
                    for line in lines[1:]:
                        if ': ' in line:
                            key, value = line.split(': ', 1)
                            headers[key] = value
                    
                    traffic_info = {
                        "timestamp": datetime.now().strftime("%H:%M:%S"),
                        "src_ip": packet[IP].src,
                        "dst_ip": packet[IP].dst,
                        "dst_port": packet[TCP].dport,
                        "method": method_line.split()[0],
                        "url": method_line.split()[1] if len(method_line.split()) > 1 else "",
                        "host": headers.get("Host", "Unknown")
                    }
                    
                    http_traffic.append(traffic_info)
                    print(f"  {Colors.RED}🚨 HTTP: {traffic_info['src_ip']} → {traffic_info['host']}{traffic_info['url']}{Colors.ENDC}")
        except:
            pass
    
    try:
        from scapy.all import sniff
        print(f"{Colors.YELLOW}  ⏳ Capturing packets (press Ctrl+C to stop early)...{Colors.ENDC}")
        sniff(iface=interface, prn=packet_handler, timeout=duration, store=False, 
              filter="tcp port 80 or tcp port 8080 or tcp port 8000")
        
        print(f"\n{Colors.GREEN}  ✓ Captured {packet_count} packets, {len(http_traffic)} HTTP requests{Colors.ENDC}")
        
        if len(http_traffic) > 0:
            print(f"\n{Colors.RED}⚠️  WARNING: Unencrypted HTTP traffic detected!{Colors.ENDC}")
            print(f"{Colors.RED}   This network transmits data without encryption.{Colors.ENDC}")
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}  ⏸  Traffic capture stopped by user{Colors.ENDC}")
    except Exception as e:
        print(f"{Colors.RED}  ❌ Traffic sniffing error: {e}{Colors.ENDC}")
    
    return http_traffic

def detect_os_from_ttl(ip):
    """Detect OS based on TTL value"""
    try:
        response = sr1(IP(dst=ip)/ICMP(), timeout=2, verbose=0)
        if response:
            ttl = response.ttl
            # Common TTL values:
            # Windows: 128, Linux: 64, Cisco: 255, macOS: 64
            if ttl <= 64:
                return "Linux/Unix/macOS" if ttl > 32 else "Unknown"
            elif ttl <= 128:
                return "Windows"
            elif ttl <= 255:
                return "Network Device/Router"
    except:
        pass
    return "Unknown"

def detect_device_type(mac, hostname, open_ports):
    """Detect device type based on various indicators"""
    mac_lower = mac.lower()
    hostname_lower = hostname.lower() if hostname != "Unknown" else ""
    
    # Router/Gateway indicators
    if any(x in hostname_lower for x in ['router', 'gateway', 'gw', 'modem']):
        return "Router/Gateway"
    
    # IoT/Smart devices
    if any(x in mac_lower[:8] for x in ['espressif', 'raspberry', 'arduino']):
        return "IoT Device"
    
    # Mobile devices
    if any(x in hostname_lower for x in ['iphone', 'android', 'mobile', 'phone']):
        return "Mobile Device"
    
    # Printers
    if any(x in hostname_lower for x in ['printer', 'hp', 'canon', 'epson']):
        return "Printer"
    if open_ports and any(p.get('port') in [515, 631, 9100] for p in open_ports):
        return "Printer"
    
    # Computers
    if open_ports and any(p.get('port') in [22, 3389, 5900] for p in open_ports):
        return "Computer"
    
    # Web servers
    if open_ports and any(p.get('port') in [80, 443, 8080] for p in open_ports):
        return "Server/Web Device"
    
    return "Unknown"

def get_service_banner(ip, port, timeout=2):
    """Grab service banner for version detection"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((ip, port))
        
        # Send HTTP request for web services
        if port in [80, 8080, 8000, 8008, 8888, 9000]:
            sock.send(b"GET / HTTP/1.1\r\nHost: " + ip.encode() + b"\r\n\r\n")
        # Send SMTP EHLO for mail servers
        elif port == 25:
            sock.send(b"EHLO test\r\n")
        # Just receive for other services
        
        banner = sock.recv(1024).decode('utf-8', errors='ignore').strip()
        sock.close()
        
        # Extract useful info from banner
        if banner:
            # Limit banner length
            if len(banner) > 100:
                banner = banner[:97] + "..."
            return banner
    except:
        pass
    return None

def get_vendor(mac):
    """Get vendor from MAC address (expanded database)"""
    # Expanded MAC vendor database
    oui_prefixes = {
        # Major manufacturers
        "00:50:f2": "Microsoft",
        "00:1a:11": "Google",
        "00:1e:c2": "Apple",
        "00:25:00": "Apple",
        "00:cd:fe": "Apple",
        "a4:83:e7": "Apple",
        "b8:27:eb": "Raspberry Pi Foundation",
        "dc:a6:32": "Raspberry Pi Foundation",
        "00:0c:29": "VMware",
        "08:00:27": "Oracle VirtualBox"
    }
    
    prefix = mac[:8].lower()
    return oui_prefixes.get(prefix, "Unknown")

def get_hostname(ip):
    """Attempt to resolve hostname from IP"""
    try:
        hostname = socket.gethostbyaddr(ip)[0]
        return hostname
    except:
        return "Unknown"

# ============================================================
# PORT SCANNING (Active Mode)
# ============================================================
def scan_common_ports(ip, ports=None):
    """Scan common ports on a target IP and detect HTTP traffic"""
    if ports is None:
        # Common ports to scan (expanded list)
        ports = [21, 22, 23, 25, 53, 80, 110, 143, 443, 445, 3306, 3389, 5900, 8000, 8008, 8080, 8443, 8888, 9000]
    
    open_ports = []
    
    print(f"{Colors.YELLOW}  ⏳ Scanning {ip} for open ports...{Colors.ENDC}", end='', flush=True)
    
    for port in ports:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.5)
            result = sock.connect_ex((ip, port))
            
            if result == 0:
                service = get_service_name(port)
                port_info = {"port": port, "service": service, "state": "open"}
                
                # Detect HTTP/HTTPS services
                if port in [80, 8000, 8008, 8080, 8888, 9000]:
                    port_info["protocol"] = "HTTP"
                    port_info["security"] = "UNENCRYPTED"
                elif port in [443, 8443]:
                    port_info["protocol"] = "HTTPS"
                    port_info["security"] = "ENCRYPTED"
                
                # Try to grab service banner
                banner = get_service_banner(ip, port, timeout=1)
                if banner:
                    port_info["banner"] = banner
                    # Extract version info from common banners
                    if "Server:" in banner:
                        server_line = [line for line in banner.split('\n') if 'Server:' in line]
                        if server_line:
                            port_info["version"] = server_line[0].replace('Server:', '').strip()
                    elif port == 22 and "SSH" in banner:
                        port_info["version"] = banner.split('\n')[0].strip()
                
                open_ports.append(port_info)
            
            sock.close()
        except:
            pass
    
    if open_ports:
        print(f"\r{Colors.GREEN}  ✓ Found {len(open_ports)} open port(s) on {ip}{Colors.ENDC}")
        for p in open_ports:
            security_flag = ""
            if p.get("protocol") == "HTTP":
                security_flag = f" {Colors.RED}[UNENCRYPTED!]{Colors.ENDC}"
            elif p.get("protocol") == "HTTPS":
                security_flag = f" {Colors.GREEN}[ENCRYPTED]{Colors.ENDC}"
            print(f"    {Colors.YELLOW}→ Port {p['port']}/tcp ({p['service']}){security_flag}{Colors.ENDC}")
    else:
        print(f"\r{Colors.DIM}  • No common ports open on {ip}{Colors.ENDC}")
    
    return open_ports

def get_service_name(port):
    """Get common service name for port"""
    services = {
        21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP",
        53: "DNS", 80: "HTTP", 110: "POP3", 143: "IMAP",
        443: "HTTPS", 445: "SMB", 3306: "MySQL", 3389: "RDP",
        5900: "VNC", 8000: "HTTP-Alt", 8008: "HTTP-Alt", 
        8080: "HTTP-Proxy", 8443: "HTTPS-Alt", 8888: "HTTP-Alt", 9000: "HTTP-Alt"
    }
    return services.get(port, "Unknown")

# ============================================================
# GATEWAY ANALYSIS
# ============================================================
def analyze_gateway(gateway_ip):
    """Analyze gateway/router for common vulnerabilities"""
    print(f"\n{Colors.CYAN}🌐 Analyzing gateway: {gateway_ip}{Colors.ENDC}")
    
    gateway_info = {
        "ip": gateway_ip,
        "reachable": False,
        "open_ports": [],
        "http_service": False,
        "https_service": False,
        "upnp_enabled": False
    }
    
    # Check if gateway is reachable
    try:
        response = sr1(IP(dst=gateway_ip)/ICMP(), timeout=2, verbose=0)
        if response:
            gateway_info["reachable"] = True
            print(f"{Colors.GREEN}  ✓ Gateway is reachable{Colors.ENDC}")
    except:
        print(f"{Colors.YELLOW}  ⚠ Gateway ping failed{Colors.ENDC}")
    
    # Check common router ports
    common_router_ports = [80, 443, 8080, 8443, 23, 22, 21]
    
    for port in common_router_ports:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex((gateway_ip, port))
            sock.close()
            
            if result == 0:
                service = get_service_name(port)
                gateway_info["open_ports"].append({"port": port, "service": service})
                
                if port in [80, 8080]:
                    gateway_info["http_service"] = True
                if port in [443, 8443]:
                    gateway_info["https_service"] = True
                
                print(f"{Colors.YELLOW}  ⚠ Port {port}/tcp ({service}) is open{Colors.ENDC}")
        except:
            pass
    
    return gateway_info

# ============================================================
# VULNERABILITY CHECKS
# ============================================================
def check_vulnerabilities(devices, gateway_info):
    """Check for common vulnerabilities"""
    print(f"\n{Colors.CYAN}🔒 Checking for vulnerabilities...{Colors.ENDC}")
    
    vulnerabilities = []
    
    # Check for insecure services
    for device in devices:
        for port_info in device.get("open_ports", []):
            port = port_info["port"]
            service = port_info["service"]
            
            # Insecure protocols
            if port in [21, 23]:  # FTP, Telnet
                vuln = {
                    "severity": "High",
                    "type": "Insecure Protocol",
                    "device": device["ip"],
                    "description": f"{service} is unencrypted and transmits credentials in plaintext",
                    "recommendation": f"Replace {service} with secure alternatives (SSH, SFTP)"
                }
                vulnerabilities.append(vuln)
                print(f"{Colors.RED}  ⚠ HIGH: Insecure {service} on {device['ip']}{Colors.ENDC}")
            
            # HTTP services (unencrypted web traffic)
            elif port_info.get("protocol") == "HTTP":
                vuln = {
                    "severity": "Medium",
                    "type": "Unencrypted Web Service",
                    "device": device["ip"],
                    "description": f"HTTP service on port {port} transmits data without encryption",
                    "recommendation": "Enable HTTPS/TLS encryption for web services"
                }
                vulnerabilities.append(vuln)
                print(f"{Colors.YELLOW}  ⚠ MEDIUM: Unencrypted HTTP on {device['ip']}:{port}{Colors.ENDC}")
    
    # Check gateway vulnerabilities
    if gateway_info.get("http_service"):
        vuln = {
            "severity": "Medium",
            "type": "Unencrypted Management Interface",
            "device": gateway_info["ip"],
            "description": "Router admin interface accessible over HTTP (unencrypted)",
            "recommendation": "Enable HTTPS-only access for router management"
        }
        vulnerabilities.append(vuln)
        print(f"{Colors.YELLOW}  ⚠ MEDIUM: HTTP admin interface on gateway{Colors.ENDC}")
    
    # Check for HTTP traffic (if captured)
    if scan_results.get("http_traffic"):
        vuln = {
            "severity": "High",
            "type": "Unencrypted Network Traffic",
            "device": "Network",
            "description": f"Detected {len(scan_results['http_traffic'])} unencrypted HTTP requests on the network",
            "recommendation": "Use HTTPS for all web communications. Avoid transmitting sensitive data over HTTP."
        }
        vulnerabilities.append(vuln)
        print(f"{Colors.RED}  ⚠ HIGH: Active unencrypted HTTP traffic detected ({len(scan_results['http_traffic'])} requests){Colors.ENDC}")
    
    if not vulnerabilities:
        print(f"{Colors.GREEN}  ✓ No critical vulnerabilities detected{Colors.ENDC}")
    
    return vulnerabilities

# ============================================================
# DNS & DHCP ANALYSIS
# ============================================================
def analyze_dns(dns_servers):
    """Analyze DNS configuration"""
    print(f"\n{Colors.CYAN}🌐 Analyzing DNS configuration...{Colors.ENDC}")
    
    dns_info = {
        "servers": dns_servers,
        "responsive": [],
        "issues": []
    }
    
    for dns in dns_servers:
        try:
            # Simple DNS check
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((dns, 53))
            sock.close()
            
            if result == 0:
                dns_info["responsive"].append(dns)
                print(f"{Colors.GREEN}  ✓ DNS server {dns} is responsive{Colors.ENDC}")
            else:
                dns_info["issues"].append(f"DNS server {dns} is not responsive")
                print(f"{Colors.RED}  ✗ DNS server {dns} is not responsive{Colors.ENDC}")
        except:
            dns_info["issues"].append(f"DNS server {dns} check failed")
    
    return dns_info

# ============================================================
# REPORT GENERATION
# ============================================================
def generate_recommendations(scan_results):
    """Generate security recommendations based on findings"""
    recommendations = []
    
    # Check for high-risk vulnerabilities
    high_risk = [v for v in scan_results["vulnerabilities"] if v["severity"] == "High"]
    if high_risk:
        recommendations.append({
            "priority": "Critical",
            "title": "Address High-Risk Vulnerabilities",
            "description": f"Found {len(high_risk)} high-risk vulnerabilities that require immediate attention"
        })
    
    # Check for open management interfaces
    if scan_results.get("gateway_info", {}).get("http_service"):
        recommendations.append({
            "priority": "High",
            "title": "Secure Router Management Interface",
            "description": "Enable HTTPS and disable HTTP access to router admin panel"
        })
    
    # Check device count
    device_count = len(scan_results.get("devices", []))
    if device_count > 10:
        recommendations.append({
            "priority": "Medium",
            "title": "Review Connected Devices",
            "description": f"Found {device_count} devices. Ensure all are authorized and necessary"
        })
    
    # General recommendations
    recommendations.append({
        "priority": "Low",
        "title": "Regular Security Audits",
        "description": "Perform regular network security scans to detect new vulnerabilities"
    })
    
    return recommendations

def save_results(results, output_file):
    """Save scan results to NDJSON file (one device per line) + summary JSON"""
    print(f"\n{Colors.CYAN}💾 Saving results to {output_file}...{Colors.ENDC}")
    
    try:
        # Save NDJSON format (one device per line with enriched metadata)
        with open(output_file, 'w') as f:
            # Add network metadata to each device entry
            network_meta = {
                "timestamp": results["timestamp"],
                "ssid": results["ssid"],
                "interface": results["interface"],
                "gateway": results.get("connection_info", {}).get("gateway"),
                "network": results.get("network_info", {}).get("network")
            }
            
            for device in results.get("devices", []):
                # Create enriched device entry with network context
                device_entry = {
                    **network_meta,
                    "device_type": "host",
                    "ip": device.get("ip"),
                    "mac": device.get("mac"),
                    "vendor": device.get("vendor"),
                    "hostname": device.get("hostname"),
                    "open_ports": device.get("open_ports", []),
                    "risk": "Unknown"  # Will be calculated based on ports/vulns
                }
                
                # Assess risk based on open ports
                if device_entry["open_ports"]:
                    insecure_ports = [21, 23, 445, 139, 3389]
                    if any(p["port"] in insecure_ports for p in device_entry["open_ports"]):
                        device_entry["risk"] = "High"
                    elif len(device_entry["open_ports"]) > 5:
                        device_entry["risk"] = "Medium"
                    else:
                        device_entry["risk"] = "Low"
                else:
                    device_entry["risk"] = "Low"
                
                f.write(json.dumps(device_entry) + '\n')
            
            # Add gateway as a special device entry if present
            if results.get("gateway_info"):
                gateway = results["gateway_info"]
                gateway_entry = {
                    **network_meta,
                    "device_type": "gateway",
                    "ip": gateway.get("ip"),
                    "mac": gateway.get("mac", "Unknown"),
                    "vendor": gateway.get("vendor", "Unknown"),
                    "hostname": "Gateway/Router",
                    "open_ports": gateway.get("open_ports", []),
                    "http_service": gateway.get("http_service", False),
                    "upnp_enabled": gateway.get("upnp_enabled", False),
                    "risk": "High" if gateway.get("http_service") or gateway.get("upnp_enabled") else "Medium"
                }
                f.write(json.dumps(gateway_entry) + '\n')
        
        # Also save complete JSON summary for compatibility and detailed analysis
        summary_file = output_file.replace('.ndjson', '_summary.json')
        with open(summary_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"{Colors.GREEN}✓ Results saved successfully{Colors.ENDC}")
        print(f"{Colors.DIM}  • NDJSON: {output_file}{Colors.ENDC}")
        print(f"{Colors.DIM}  • Summary: {summary_file}{Colors.ENDC}")
    except Exception as e:
        print(f"{Colors.RED}❌ Error saving results: {e}{Colors.ENDC}")

# ============================================================
# MAIN SCAN FUNCTION
# ============================================================
def perform_post_auth_scan():
    """Main function to perform post-authentication scanning"""

    # Validate SSID exists before attempting connection
    print(f"{Colors.CYAN}🔍 Validating network '{args.ssid}' exists...{Colors.ENDC}")
    
    ssid_found = False
    available_networks = []
    
    # First, try to check pre-auth scan results if available
    scan_dir = Path("results")
    if scan_dir.exists():
        # Find most recent wifi_scan file
        scan_files = sorted(scan_dir.glob("scan_*/wifi_scan*.ndjson"), reverse=True)
        if scan_files:
            try:
                print(f"{Colors.CYAN}  Checking pre-authentication scan results...{Colors.ENDC}")
                with open(scan_files[0], 'r') as f:
                    for line in f:
                        try:
                            data = json.loads(line)
                            # Check both lowercase and uppercase field names
                            ssid = data.get("ssid") or data.get("SSID")
                            if ssid:
                                available_networks.append(ssid)
                                if ssid == args.ssid:
                                    ssid_found = True
                                    signal = data.get("signal") or data.get("Signal", "?")
                                    channel = data.get("channel") or data.get("Channel", "?")
                                    security = data.get("security") or data.get("Security", "?")
                                    print(f"{Colors.GREEN}  ✓ Found in pre-auth scan: Signal={signal}, Channel={channel}, Security={security}{Colors.ENDC}")
                                    break
                        except:
                            continue
            except Exception as e:
                print(f"{Colors.YELLOW}  ⚠ Could not read pre-auth scan: {e}{Colors.ENDC}")
    
    # If not found in pre-auth scan, do live network scan
    if not ssid_found:
        try:
            print(f"{Colors.CYAN}  Performing live network scan...{Colors.ENDC}")
            scan_result = subprocess.run(
                ["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi", "list"],
                capture_output=True, text=True, timeout=10
            )
            
            for line in scan_result.stdout.strip().split('\n'):
                if line and ':' in line:
                    parts = line.split(':')
                    ssid = parts[0]
                    if ssid:
                        available_networks.append(ssid)
                        if ssid == args.ssid:
                            ssid_found = True
                            signal = parts[1] if len(parts) > 1 else "?"
                            security = parts[2] if len(parts) > 2 else "?"
                            print(f"{Colors.GREEN}  ✓ Found in live scan: Signal={signal}, Security={security}{Colors.ENDC}")
        except FileNotFoundError:
            print(f"{Colors.YELLOW}  ⚠ NetworkManager not available for live scan{Colors.ENDC}")
        except Exception as e:
            print(f"{Colors.YELLOW}  ⚠ Live scan error: {e}{Colors.ENDC}")
    
    # Final validation
    if not ssid_found and available_networks:
        print(f"\n{Colors.RED}❌ Network '{args.ssid}' not found!{Colors.ENDC}")
        print(f"{Colors.YELLOW}📡 Available networks ({len(set(available_networks))}): {Colors.ENDC}")
        unique_networks = list(set(available_networks))[:15]
        for network in sorted(unique_networks):
            print(f"   • {network}")
        if len(set(available_networks)) > 15:
            print(f"   ... and {len(set(available_networks)) - 15} more")
        print(f"\n{Colors.YELLOW}💡 Tip: The network may be hidden, out of range, or the name might be misspelled.{Colors.ENDC}")
        print(f"{Colors.YELLOW}💡 Ensure you completed the pre-authentication scan first (Option 1 or 2).{Colors.ENDC}")
        sys.exit(1)
    elif ssid_found:
        print(f"{Colors.GREEN}✓ Network '{args.ssid}' validated successfully{Colors.ENDC}")
    else:
        print(f"{Colors.YELLOW}⚠ Could not validate SSID (no scan data available). Attempting connection anyway...{Colors.ENDC}")

    # Check if interface is in monitor mode and try to fix it
    try:
        mode_check = subprocess.run(['iwconfig', args.interface], 
                                   capture_output=True, text=True, timeout=5)
        if "Mode:Monitor" in mode_check.stdout:
            print(f"{Colors.YELLOW}⚠ Interface {args.interface} is in monitor mode.{Colors.ENDC}")
            print(f"{Colors.CYAN}Attempting to switch to managed mode...{Colors.ENDC}")
            
            # Try to stop monitor mode
            subprocess.run(['airmon-ng', 'stop', args.interface], 
                          capture_output=True)
            time.sleep(3)
            
            # Set to managed mode
            subprocess.run(['ip', 'link', 'set', args.interface, 'down'], 
                          capture_output=True)
            subprocess.run(['iwconfig', args.interface, 'mode', 'managed'], 
                          capture_output=True)
            subprocess.run(['ip', 'link', 'set', args.interface, 'up'], 
                          capture_output=True)
            time.sleep(3)
            
            # Verify mode change
            mode_check = subprocess.run(['iwconfig', args.interface], 
                                       capture_output=True, text=True)
            if "Mode:Monitor" in mode_check.stdout:
                print(f"{Colors.RED}❌ Failed to switch to managed mode. Please manually switch the interface.{Colors.ENDC}")
                sys.exit(1)
            else:
                print(f"{Colors.GREEN}✓ Interface switched to managed mode{Colors.ENDC}")
    except Exception as e:
        print(f"{Colors.YELLOW}⚠ Could not verify interface mode: {e}{Colors.ENDC}")

    password = resolve_password()
    
    # Connect to network
    if not connect_to_network(args.ssid, password, args.interface):
        print(f"{Colors.RED}❌ Failed to connect to network. Exiting.{Colors.ENDC}")
        sys.exit(1)
    
    # Get connection info
    conn_info = get_connection_info(args.interface)
    scan_results["connection_info"] = conn_info
    
    if not conn_info["ip_address"]:
        print(f"{Colors.RED}❌ Failed to obtain IP address. Exiting.{Colors.ENDC}")
        sys.exit(1)
    
    # Verify gateway is reachable
    if conn_info["gateway"]:
        print(f"{Colors.YELLOW}⏳ Verifying gateway connectivity...{Colors.ENDC}")
        try:
            ping_result = subprocess.run(
                ["ping", "-c", "2", "-W", "2", conn_info["gateway"]],
                capture_output=True,
                timeout=5
            )
            if ping_result.returncode != 0:
                print(f"{Colors.RED}❌ Cannot reach gateway {conn_info['gateway']}. Not actually connected!{Colors.ENDC}")
                print(f"{Colors.RED}❌ The network '{args.ssid}' may not exist or password is incorrect.{Colors.ENDC}")
                sys.exit(1)
            print(f"{Colors.GREEN}✓ Gateway is reachable{Colors.ENDC}")
        except:
            print(f"{Colors.RED}❌ Gateway verification failed{Colors.ENDC}")
            sys.exit(1)
    else:
        print(f"{Colors.RED}❌ No gateway found. Not properly connected!{Colors.ENDC}")
        sys.exit(1)
    
    # Calculate network CIDR
    ip = ipaddress.IPv4Address(conn_info["ip_address"])
    if not conn_info.get("netmask"):
        print(f"{Colors.RED}❌ Could not determine netmask for interface {args.interface}. Exiting.{Colors.ENDC}")
        sys.exit(1)

    netmask = ipaddress.IPv4Address(conn_info["netmask"])
    network = ipaddress.IPv4Network(f"{conn_info['ip_address']}/{conn_info['netmask']}", strict=False)
    network_cidr = str(network)
    
    scan_results["network_info"] = {
        "network": network_cidr,
        "broadcast": str(network.broadcast_address),
        "hosts": network.num_addresses - 2
    }
    
    # Discover devices
    devices = discover_devices(network_cidr)
    
    # Identify the real gateway from discovered devices (X.X.X.1)
    real_gateway_ip = None
    gateway_device = None
    for device in devices:
        # Gateway is typically X.X.X.1
        if device["ip"].endswith(".1"):
            real_gateway_ip = device["ip"]
            gateway_device = device
            print(f"{Colors.CYAN}🌐 Detected gateway: {real_gateway_ip} (MAC: {device['mac']}){Colors.ENDC}")
            break
    
    # Try to get gateway MAC from pre-auth scan (BSSID)
    gateway_mac_from_scan = None
    gateway_vendor_from_scan = None
    scan_dir = Path("results")
    
    print(f"{Colors.CYAN}🔍 Looking for gateway MAC from pre-auth scan...{Colors.ENDC}")
    
    if not scan_dir.exists():
        print(f"{Colors.YELLOW}  ⚠ Results directory not found: {scan_dir.absolute()}{Colors.ENDC}")
    else:
        print(f"{Colors.GREEN}  ✓ Results directory exists: {scan_dir.absolute()}{Colors.ENDC}")
        # Look for both naming patterns: wifi_scan_YYYYMMDD_HHMMSS.ndjson and wifi_scan.ndjson
        scan_files = sorted(scan_dir.glob("scan_*/wifi_scan*.ndjson"), reverse=True)
        
        if not scan_files:
            print(f"{Colors.YELLOW}  ⚠ No wifi_scan_*.ndjson files found in {scan_dir.absolute()}/scan_*/{Colors.ENDC}")
            # List what's actually there
            all_files = list(scan_dir.glob("**/*.ndjson"))
            if all_files:
                print(f"{Colors.YELLOW}  Found these NDJSON files instead:{Colors.ENDC}")
                for f in all_files[:5]:
                    print(f"{Colors.DIM}    - {f}{Colors.ENDC}")
        else:
            scan_file = scan_files[0]
            print(f"{Colors.GREEN}  ✓ Found scan file: {scan_file}{Colors.ENDC}")
            try:
                with open(scan_file, 'r') as f:
                    lines = f.readlines()
                    print(f"{Colors.CYAN}  Reading {len(lines)} lines from scan file...{Colors.ENDC}")
                    
                    found_ssid = False
                    for line in lines:
                        try:
                            data = json.loads(line)
                            # Try both uppercase and lowercase field names
                            ssid = data.get("ssid") or data.get("SSID")
                            bssid = data.get("bssid") or data.get("BSSID")
                            
                            if ssid == args.ssid:
                                found_ssid = True
                                if bssid:
                                    gateway_mac_from_scan = bssid
                                    gateway_vendor_from_scan = get_vendor(gateway_mac_from_scan)
                                    print(f"{Colors.GREEN}  ✓ Found SSID '{args.ssid}' with BSSID: {gateway_mac_from_scan} ({gateway_vendor_from_scan}){Colors.ENDC}")
                                    break
                                else:
                                    print(f"{Colors.YELLOW}  ⚠ Found SSID '{args.ssid}' but no BSSID in data{Colors.ENDC}")
                        except json.JSONDecodeError as e:
                            print(f"{Colors.YELLOW}  ⚠ Failed to parse line: {e}{Colors.ENDC}")
                            continue
                    
                    if not found_ssid:
                        print(f"{Colors.YELLOW}  ⚠ SSID '{args.ssid}' not found in scan file{Colors.ENDC}")
                        print(f"{Colors.YELLOW}  Available SSIDs in scan:{Colors.ENDC}")
                        f.seek(0)
                        ssids = set()
                        for line in f:
                            try:
                                data = json.loads(line)
                                ssid = data.get("ssid") or data.get("SSID")
                                if ssid:
                                    ssids.add(ssid)
                            except:
                                pass
                        for ssid in sorted(list(ssids))[:10]:
                            print(f"{Colors.DIM}    - {ssid}{Colors.ENDC}")
                            
            except Exception as e:
                print(f"{Colors.RED}  ❌ Error reading scan file: {e}{Colors.ENDC}")
                import traceback
                traceback.print_exc()
    
    # If we found the real gateway, update connection info and remove from devices list
    if real_gateway_ip and real_gateway_ip != conn_info["gateway"]:
        print(f"{Colors.YELLOW}⚠ Correcting gateway from {conn_info['gateway']} to {real_gateway_ip}{Colors.ENDC}")
        conn_info["gateway"] = real_gateway_ip
        
        # Prefer MAC from pre-auth scan (BSSID), fallback to discovered device MAC
        if gateway_mac_from_scan:
            conn_info["gateway_mac"] = gateway_mac_from_scan
            conn_info["gateway_vendor"] = gateway_vendor_from_scan
            scan_results["network_info"]["gateway_mac"] = gateway_mac_from_scan
            scan_results["network_info"]["gateway_vendor"] = gateway_vendor_from_scan
        elif gateway_device:
            conn_info["gateway_mac"] = gateway_device["mac"]
            conn_info["gateway_vendor"] = gateway_device["vendor"]
            scan_results["network_info"]["gateway_mac"] = gateway_device["mac"]
            scan_results["network_info"]["gateway_vendor"] = gateway_device["vendor"]
        
        # Remove gateway from devices list to prevent duplication in report
        devices = [d for d in devices if d["ip"] != real_gateway_ip]
    
    # Active scanning (if enabled)
    if args.active:
        print(f"\n{Colors.YELLOW}🔍 Active scanning enabled - performing detailed nmap analysis...{Colors.ENDC}")
        scannable_devices = [d for d in devices if d["ip"] != conn_info["ip_address"]]
        total = len(scannable_devices)
        
        for idx, device in enumerate(scannable_devices, 1):
            # Use nmap for comprehensive scanning
            print(f"{Colors.CYAN}  [{idx}/{total}] Scanning {device['ip']} with nmap...{Colors.ENDC}")
            try:
                # nmap -sV for version detection, -O for OS detection, -T4 for faster scan
                # -Pn: Skip ping test (treat all hosts as online, helpful with firewalls)
                nmap_cmd = ["nmap", "-Pn", "-sV", "-O", "-T4", "--osscan-guess", device["ip"]]
                nmap_result = subprocess.run(nmap_cmd, capture_output=True, text=True)
                
                if nmap_result.returncode == 0:
                        # Parse open ports and services
                        for line in nmap_result.stdout.split('\n'):
                            if '/tcp' in line and 'open' in line:
                                parts = line.split()
                                port_service = parts[0].split('/')[0]
                                service_name = parts[2] if len(parts) > 2 else "unknown"
                                version_info = ' '.join(parts[3:]) if len(parts) > 3 else ""
                                
                                port_info = {
                                    "port": int(port_service),
                                    "service": service_name,
                                    "state": "open"
                                }
                                
                                if version_info:
                                    port_info["version"] = version_info
                                
                                # Mark HTTP/HTTPS
                                if int(port_service) in [80, 8000, 8008, 8080, 8888, 9000]:
                                    port_info["protocol"] = "HTTP"
                                    port_info["security"] = "UNENCRYPTED"
                                elif int(port_service) in [443, 8443]:
                                    port_info["protocol"] = "HTTPS"
                                    port_info["security"] = "ENCRYPTED"
                                
                                device["open_ports"].append(port_info)
                        
                        # Parse OS detection
                        os_section = False
                        for line in nmap_result.stdout.split('\n'):
                            if "OS details:" in line:
                                os_info = line.split("OS details:")[1].strip()
                                device["os"] = os_info
                            elif "Aggressive OS guesses:" in line:
                                os_section = True
                            elif os_section and '%' in line:
                                # Get best OS guess
                                os_match = re.search(r'([^(]+)\s+\((\d+)%\)', line)
                                if os_match:
                                    device["os"] = os_match.group(1).strip()
                                    os_section = False
                        
                        # Display results
                        if device["open_ports"]:
                            print(f"{Colors.GREEN}  ✓ Found {len(device['open_ports'])} open port(s){Colors.ENDC}")
                            for p in device["open_ports"][:5]:
                                version_str = f" - {p.get('version', '')}" if p.get('version') else ""
                                security_flag = ""
                                if p.get("protocol") == "HTTP":
                                    security_flag = f" {Colors.RED}[UNENCRYPTED!]{Colors.ENDC}"
                                elif p.get("protocol") == "HTTPS":
                                    security_flag = f" {Colors.GREEN}[ENCRYPTED]{Colors.ENDC}"
                                print(f"    {Colors.YELLOW}→ Port {p['port']}/tcp ({p['service']}){version_str}{security_flag}{Colors.ENDC}")
                        else:
                            print(f"{Colors.DIM}  • No open ports detected{Colors.ENDC}")
                else:
                    # Fallback to basic port scan
                    device["open_ports"] = scan_common_ports(device["ip"])
            
            except Exception as e:
                print(f"{Colors.YELLOW}  ⚠ nmap error: {e}, using basic scan{Colors.ENDC}")
                device["open_ports"] = scan_common_ports(device["ip"])
            
            # Update device type based on discovered ports
            device["device_type"] = detect_device_type(device["mac"], device["hostname"], device["open_ports"])
            time.sleep(1)  # Be polite
        
        # Sniff HTTP traffic to detect unencrypted communications
        http_traffic = sniff_http_traffic(args.interface, duration=30)
        scan_results["http_traffic"] = http_traffic
    
    scan_results["devices"] = devices
    
    # Analyze gateway
    if conn_info["gateway"]:
        gateway_info = analyze_gateway(conn_info["gateway"])
        # Add MAC address from connection info if available
        if conn_info.get("gateway_mac"):
            gateway_info["mac"] = conn_info["gateway_mac"]
            gateway_info["vendor"] = conn_info.get("gateway_vendor", "Unknown")
        scan_results["gateway_info"] = gateway_info
    
    # Check vulnerabilities
    vulnerabilities = check_vulnerabilities(devices, scan_results.get("gateway_info", {}))
    scan_results["vulnerabilities"] = vulnerabilities
    
    # Analyze DNS
    if conn_info["dns_servers"]:
        dns_info = analyze_dns(conn_info["dns_servers"])
        scan_results["dns_info"] = dns_info
    
    # Generate recommendations
    recommendations = generate_recommendations(scan_results)
    scan_results["recommendations"] = recommendations
    
    # Save results
    save_results(scan_results, args.out)
    
    # Print summary
    print_summary()

# ============================================================
# SUMMARY PRINTER
# ============================================================
def print_summary():
    """Print scan summary"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.CYAN}📊 POST-AUTHENTICATION SCAN SUMMARY{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.ENDC}\n")
    
    print(f"{Colors.BOLD}Network:{Colors.ENDC} {scan_results['ssid']}")
    print(f"{Colors.BOLD}Your IP:{Colors.ENDC} {scan_results['connection_info'].get('ip_address')}")
    print(f"{Colors.BOLD}Gateway:{Colors.ENDC} {scan_results['connection_info'].get('gateway')}")
    print(f"{Colors.BOLD}Devices Found:{Colors.ENDC} {len(scan_results['devices'])}")
    
    # Show HTTP traffic if detected
    if scan_results.get("http_traffic"):
        http_count = len(scan_results["http_traffic"])
        print(f"{Colors.BOLD}HTTP Traffic:{Colors.ENDC} {Colors.RED}{http_count} unencrypted requests detected{Colors.ENDC}")
    
    vuln_count = len(scan_results.get("vulnerabilities", []))
    if vuln_count > 0:
        high = sum(1 for v in scan_results["vulnerabilities"] if v["severity"] == "High")
        med = sum(1 for v in scan_results["vulnerabilities"] if v["severity"] == "Medium")
        print(f"{Colors.BOLD}Vulnerabilities:{Colors.ENDC} {Colors.RED}{high} High{Colors.ENDC} | {Colors.YELLOW}{med} Medium{Colors.ENDC}")
    else:
        print(f"{Colors.BOLD}Vulnerabilities:{Colors.ENDC} {Colors.GREEN}None detected{Colors.ENDC}")
    
    print(f"\n{Colors.GREEN}✓ Scan complete! Results saved to {args.out}{Colors.ENDC}\n")

# ============================================================
# MAIN ENTRY POINT
# ============================================================
if __name__ == "__main__":
    # Show legal warning
    if not args.skip_warning:
        show_legal_warning()
    
    # Check for root privileges
    if os.geteuid() != 0:
        print(f"{Colors.RED}{Colors.BOLD}❌ Error: This script requires root privileges!{Colors.ENDC}")
        print(f"{Colors.YELLOW}💡 Run with: sudo python3 {sys.argv[0]} {' '.join(sys.argv[1:])}{Colors.ENDC}\n")
        sys.exit(1)
    
    # Print banner
    banner = f"""
{Colors.BOLD}{Colors.CYAN}╔══════════════════════════════════════════════════════════╗
║                                                          ║
║   🛡️  WiFi Security Analyzer - Post-Auth Scanner  🛡️   ║
║                                                          ║
║        {Colors.YELLOW}Network Security Assessment Tool{Colors.ENDC}{Colors.CYAN}               ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝{Colors.ENDC}
"""
    print(banner)
    
    try:
        perform_post_auth_scan()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}⏸  Scan interrupted by user{Colors.ENDC}")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Colors.RED}❌ Fatal error: {e}{Colors.ENDC}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
