#!/usr/bin/env python3
# ============================================================
# WiFi Security Analyzer - Network Sniffer
# Author: Group D - WiFi Security Analyzer Team
# Advanced Wi-Fi Security Analysis with Channel Statistics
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
import signal
import sys
from statistics import mean
from scapy.all import sniff, Dot11, Dot11Beacon, Dot11ProbeResp, Dot11Elt, wrpcap, RadioTap
from datetime import datetime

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

# ------------------------------------------------------------
# ⚙️ ARGUMENT PARSER
# ------------------------------------------------------------
parser = argparse.ArgumentParser(
    description=f"{Colors.BOLD}{Colors.CYAN}WiFi Security Analyzer - Network Sniffer{Colors.ENDC}",
    formatter_class=argparse.RawDescriptionHelpFormatter,
    epilog=f"""
{Colors.YELLOW}Examples:{Colors.ENDC}
  sudo python3 wifi_sniffer.py --iface <monitor_interface>
  sudo python3 wifi_sniffer.py --iface wlan0 --pcap capture.pcap
  sudo python3 wifi_sniffer.py --iface wlan1 --out my_scan.ndjson

{Colors.CYAN}Note:{Colors.ENDC} Requires root/sudo privileges and interface in monitor mode
    """
)
parser.add_argument("--iface", required=True, help="wireless interface in monitor mode (any name)")
parser.add_argument("--out", default="wifi_scan.ndjson", help="output NDJSON file (default: wifi_scan.ndjson)")
parser.add_argument("--pcap", default=None, help="optional pcap output for Wireshark analysis")
parser.add_argument("--flush-every", type=int, default=1, help="flush every N records (default: 1)")
args = parser.parse_args()

OUTFILE = args.out
PCAPFILE = args.pcap
FLUSH_EVERY = max(1, args.flush_every)

# ------------------------------------------------------------
# INTERNAL STATE
# ------------------------------------------------------------
seen = {}               # Tracks previously seen BSSIDs (to reduce spam)
buffer = []             # Stores NDJSON entries before flushing
pcap_packets = []       # Stores packets for PCAP file
channel_stats = {}      # {channel: {"bbs": set(), "rssi_map": {bssid: [rssi,...]}}}

# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def now_iso():
    """Return current local time in ISO 8601 format."""
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())

def extract_rssi(pkt):
    """Extract RSSI (signal strength) if available from RadioTap header."""
    try:
        return int(pkt.dBm_AntSignal)
    except Exception:
        return None

def get_ssid(pkt):
    """Extract SSID string from beacon/probe response."""
    try:
        if pkt.haslayer(Dot11Beacon) or pkt.haslayer(Dot11ProbeResp):
            elt = pkt.getlayer(Dot11Elt)
            if elt and elt.ID == 0 and elt.info is not None:
                return elt.info.decode(errors='ignore')
            return pkt.info.decode(errors='ignore') if getattr(pkt, "info", None) else "<hidden>"
    except Exception:
        return "<error>"

# ------------------------------------------------------------
# 📡 CHANNEL EXTRACTION
# ------------------------------------------------------------
def freq_to_channel(freq):
    """Convert Wi-Fi frequency (MHz) to channel number."""
    try:
        f = int(freq)
    except Exception:
        return None
    if 2400 <= f <= 2500:
        ch = (f - 2407) // 5
        if 1 <= ch <= 14:
            return int(ch)
    if 5000 <= f <= 60000:
        ch = (f - 5000) // 5
        if ch > 0:
            return int(ch)
    return None

def get_channel_manual(pkt):
    """Manually extract channel either from Dot11Elt ID 3 or from RadioTap frequency."""
    try:
        if pkt.haslayer(Dot11Elt):
            el = pkt.getlayer(Dot11Elt)
            while isinstance(el, Dot11Elt):
                if el.ID == 3 and el.info and len(el.info) >= 1:
                    return int(el.info[0])
                el = el.payload.getlayer(Dot11Elt)
    except Exception:
        pass

    # Fallback: derive from RadioTap frequency
    try:
        if pkt.haslayer(RadioTap):
            rt = pkt.getlayer(RadioTap)
            freq_candidates = []
            for attr in ("ChannelFrequency", "ChannelFreq", "channel_freq"):
                try:
                    val = getattr(rt, attr, None)
                    if isinstance(val, int):
                        freq_candidates.append(val)
                except Exception:
                    continue
            for f in freq_candidates:
                ch = freq_to_channel(f)
                if ch:
                    return ch
    except Exception:
        pass
    return None

# ------------------------------------------------------------
# SECURITY & RISK ANALYSIS
# ------------------------------------------------------------
def analyze_security(pkt):
    """
    Improved security detection:
      - First checks for RSN IE (ID 48) → WPA2/WPA3
      - Then checks for WPA vendor IE (ID 221, OUI 00:50:F2:01) → WPA
      - Checks privacy bit in capabilities
      - Falls back based on privacy bit status
    """
    sec_type = "Unknown"
    crypto = []
    risk = "Unknown"

    try:
        # First priority: Check for RSN/WPA information elements (most reliable)
        found_rsn = False
        found_wpa = False
        
        if pkt.haslayer(Dot11Elt):
            el = pkt.getlayer(Dot11Elt)
            while isinstance(el, Dot11Elt):
                if el.ID == 48 and el.info:  # RSN Information Element
                    found_rsn = True
                    crypto.append("RSN")
                elif el.ID == 221 and el.info and len(el.info) >= 4:  # Vendor Specific
                    if el.info[:4] == b'\x00\x50\xf2\x01':  # WPA OUI
                        found_wpa = True
                        crypto.append("WPA")
                el = el.payload.getlayer(Dot11Elt)
        
        # If we found RSN or WPA, that's definitive
        if found_rsn:
            sec_type = "WPA2/RSN"
            risk = "Low"
        elif found_wpa:
            sec_type = "WPA"
            risk = "Medium"
        else:
            # Fallback: Check privacy bit in capabilities
            privacy = False
            
            if pkt.haslayer(Dot11Beacon):
                beacon = pkt.getlayer(Dot11Beacon)
                caps = getattr(beacon, "cap", 0)
                privacy = bool(caps & 0x0010)
            elif pkt.haslayer(Dot11ProbeResp):
                probe = pkt.getlayer(Dot11ProbeResp)
                caps = getattr(probe, "cap", 0)
                privacy = bool(caps & 0x0010)
            
            if privacy:
                # Privacy bit set but no RSN/WPA found → likely WEP or hidden encryption
                sec_type = "WEP/Unknown-Encrypted"
                risk = "High"
            else:
                # No privacy bit and no RSN/WPA → truly open
                sec_type = "Open"
                risk = "High"
                
    except Exception as e:
        # On any error, mark as unknown
        sec_type = "Unknown"
        risk = "Unknown"

    return {"security": sec_type, "encryption": crypto, "risk": risk}

# ------------------------------------------------------------
# CHANNEL PERFORMANCE ANALYSIS
# ------------------------------------------------------------
def update_channel_stats(channel, bssid, rssi):
    """Track unique BSSIDs per channel and per-BSSID RSSI samples."""
    if channel is None or bssid is None:
        return
    stats = channel_stats.setdefault(channel, {"bbs": set(), "rssi_map": {}})
    stats["bbs"].add(bssid)
    if rssi is not None:
        stats["rssi_map"].setdefault(bssid, []).append(rssi)

def get_channel_analysis():
    """Compute average RSSI per channel and count unique APs."""
    analysis = []
    for ch, data in channel_stats.items():
        bss_count = len(data.get("bbs", []))
        per_bssid_avgs = []
        for bssid, rssis in data.get("rssi_map", {}).items():
            if rssis:
                per_bssid_avgs.append(mean(rssis))
        avg_rssi = mean(per_bssid_avgs) if per_bssid_avgs else None
        analysis.append({
            "channel": ch,
            "networks": bss_count,
            "avg_rssi": avg_rssi
        })
    return sorted(analysis, key=lambda x: x["channel"])

# ------------------------------------------------------------
# 📡 MAIN PACKET HANDLER
# ------------------------------------------------------------
def handle_pkt(pkt):
    """Main logic that handles each captured packet."""
    if not pkt.haslayer(Dot11):
        return

    # Only process AP beacons or probe responses
    if pkt.haslayer(Dot11Beacon) or pkt.haslayer(Dot11ProbeResp):
        bssid = pkt.addr2
        ssid = get_ssid(pkt)
        rssi = extract_rssi(pkt)
        channel = get_channel_manual(pkt)
        sec_info = analyze_security(pkt)

        # Update stats
        update_channel_stats(channel, bssid, rssi)

        record = {
            "ts": now_iso(),
            "bssid": bssid,
            "ssid": ssid,
            "rssi": rssi,
            "channel": channel,
            "security": sec_info["security"],
            "encryption": sec_info["encryption"],
            "risk": sec_info["risk"],
            "pkt_len": len(pkt)
        }

        # Avoid flooding same BSSID logs too often
        prev = seen.get(bssid)
        should_log = False
        if prev is None or abs((rssi or 0) - (prev.get("rssi") or 0)) >= 2 or time.time() - prev.get("last_ts", 0) > 30:
            should_log = True

        seen[bssid] = {"rssi": rssi, "last_ts": time.time(), "ssid": ssid}

        if should_log:
            buffer.append(record)
            if PCAPFILE:
                pcap_packets.append(pkt.copy())

            # Color-coded output based on risk
            risk_color = Colors.RED if sec_info['risk'] == 'High' else Colors.YELLOW if sec_info['risk'] == 'Medium' else Colors.GREEN
            
            timestamp = f"{Colors.DIM}{record['ts']}{Colors.ENDC}"
            ssid_display = f"{Colors.CYAN}{ssid[:30]}{Colors.ENDC}" if ssid and ssid != '<hidden>' else f"{Colors.DIM}<hidden>{Colors.ENDC}"
            signal_str = f"{Colors.GREEN if rssi and rssi > -60 else Colors.YELLOW if rssi and rssi > -70 else Colors.RED}{rssi}{Colors.ENDC}" if rssi else "?"
            channel_str = f"{Colors.BLUE}{channel}{Colors.ENDC}" if channel else "?"
            
            print(f"{timestamp} [{ssid_display}] BSSID:{Colors.DIM}{bssid}{Colors.ENDC} | CH:{channel_str} | Signal:{signal_str}dBm | {sec_info['security']} | {risk_color}Risk:{sec_info['risk']}{Colors.ENDC}")

            # Highlight risky networks
            if sec_info["risk"] == "High":
                print(f"  {Colors.RED}{Colors.BOLD}⚠️  HIGH RISK NETWORK DETECTED!{Colors.ENDC} → {ssid} ({bssid})")

            if len(buffer) >= FLUSH_EVERY:
                flush_buffer()

# ------------------------------------------------------------
# FILE OPERATIONS
# ------------------------------------------------------------
def flush_buffer():
    """Flush NDJSON buffer to disk."""
    global buffer
    if not buffer:
        return
    with open(OUTFILE, "a", encoding="utf-8") as f:
        for rec in buffer:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    buffer = []

def save_pcap():
    """Save captured packets to PCAP file (if enabled)."""
    if PCAPFILE and pcap_packets:
        wrpcap(PCAPFILE, pcap_packets, append=os.path.exists(PCAPFILE))
        print(f"Saved {len(pcap_packets)} packets to {PCAPFILE}")

# ------------------------------------------------------------
# CLEAN EXIT HANDLER
# ------------------------------------------------------------
def stop_and_exit(signum=None, frame=None):
    """Stop sniffing safely and print performance summary."""
    print(f"\n\n{Colors.YELLOW}{'='*60}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.YELLOW}Stopping sniffer...{Colors.ENDC}")
    print(f"{Colors.YELLOW}{'='*60}{Colors.ENDC}\n")
    
    print(f"{Colors.CYAN}💾 Flushing remaining data...{Colors.ENDC}")
    flush_buffer()
    save_pcap()
    
    print(f"\n{Colors.BOLD}{Colors.CYAN}📊 CHANNEL PERFORMANCE SUMMARY{Colors.ENDC}")
    print(f"{Colors.DIM}{'─'*60}{Colors.ENDC}")
    
    channel_analysis = get_channel_analysis()
    if channel_analysis:
        for entry in sorted(channel_analysis, key=lambda x: x['networks'], reverse=True):
            ch = entry['channel']
            nets = entry['networks']
            avg = entry['avg_rssi']
            avg_str = f"{avg:.1f}" if avg else "N/A"
            
            # Color code based on network density
            density_color = Colors.RED if nets > 5 else Colors.YELLOW if nets > 2 else Colors.GREEN
            
            print(f"  Channel {Colors.BOLD}{ch:3d}{Colors.ENDC}: {density_color}{nets:2d} networks{Colors.ENDC} | Avg Signal: {avg_str} dBm")
    else:
        print(f"  {Colors.DIM}No channel data collected{Colors.ENDC}")
    
    print(f"\n{Colors.GREEN}✓ Analysis complete!{Colors.ENDC}")
    print(f"{Colors.DIM}Output saved to: {OUTFILE}{Colors.ENDC}")
    if PCAPFILE:
        print(f"{Colors.DIM}PCAP saved to: {PCAPFILE}{Colors.ENDC}")
    print(f"\n{Colors.BOLD}👋 Goodbye!{Colors.ENDC}\n")
    os._exit(0)

# Handle Ctrl+C / SIGTERM gracefully
signal.signal(signal.SIGINT, stop_and_exit)
signal.signal(signal.SIGTERM, stop_and_exit)

# ------------------------------------------------------------
# STARTUP BANNER
# ------------------------------------------------------------
def print_startup_banner():
    """Display startup information"""
    banner = f"""
{Colors.BOLD}{Colors.CYAN}╔══════════════════════════════════════════════════════════╗
║                                                          ║
║     🛡️  WiFi Security Analyzer - Network Sniffer  🛡️    ║
║                                                          ║
║          {Colors.YELLOW}Capturing and Analyzing WiFi Traffic{Colors.ENDC}{Colors.CYAN}         ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝{Colors.ENDC}
"""
    print(banner)
    print(f"{Colors.BOLD}Configuration:{Colors.ENDC}")
    print(f"{Colors.DIM}{'─'*60}{Colors.ENDC}")
    print(f"  📡 Interface:      {Colors.GREEN}{args.iface}{Colors.ENDC}")
    print(f"  📁 Output File:    {Colors.CYAN}{OUTFILE}{Colors.ENDC}")
    print(f"  📦 PCAP File:      {Colors.CYAN}{PCAPFILE if PCAPFILE else 'Disabled'}{Colors.ENDC}")
    print(f"  💾 Flush Interval: Every {Colors.YELLOW}{FLUSH_EVERY}{Colors.ENDC} record(s)")
    print(f"  🕒 Started:        {Colors.DIM}{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.ENDC}")
    print(f"{Colors.DIM}{'─'*60}{Colors.ENDC}\n")
    print(f"{Colors.YELLOW}⚡ Listening for packets... Press Ctrl+C to stop{Colors.ENDC}\n")

# ------------------------------------------------------------
# MAIN ENTRY POINT
# ------------------------------------------------------------
if __name__ == "__main__":
    # Check for root privileges
    if os.geteuid() != 0:
        print(f"{Colors.RED}{Colors.BOLD}❌ Error: This script requires root privileges!{Colors.ENDC}")
        print(f"{Colors.YELLOW}💡 Run with: sudo python3 {sys.argv[0]} {' '.join(sys.argv[1:])}{Colors.ENDC}\n")
        sys.exit(1)
    
    print_startup_banner()
    
    # Initialize output file (create new/overwrite existing)
    try:
        with open(OUTFILE, "w") as f:
            pass  # Create empty file or truncate existing
        print(f"{Colors.GREEN}✓ Output file ready: {OUTFILE}{Colors.ENDC}\n")
    except Exception as e:
        print(f"{Colors.RED}❌ Error creating output file: {e}{Colors.ENDC}\n")
        sys.exit(1)
    
    # Start sniffing
    try:
        sniff(iface=args.iface, prn=handle_pkt, store=0)
    except KeyboardInterrupt:
        stop_and_exit()
    except Exception as e:
        print(f"\n{Colors.RED}❌ Error: {e}{Colors.ENDC}\n")
        sys.exit(1)
