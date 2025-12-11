#!/usr/bin/env python3
# ============================================================
# WiFi Security Analyzer - Dashboard
# Author: Group D - WiFi Security Analyzer Team
# Real-time network monitoring dashboard
# ============================================================

import json
import time
import argparse
from collections import Counter
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.live import Live
from rich.layout import Layout
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box
from pathlib import Path
from datetime import datetime

console = Console()
DATA_FILE = Path("wifi_scan.ndjson")  # Default, will be overridden by CLI arg

def load_latest_networks():
    """Load networks from current scan file only (not historical data)"""
    networks = {}
    if not DATA_FILE.exists():
        return networks

    # Read only the current scan file - don't accumulate from previous scans
    with DATA_FILE.open() as f:
        for line in f:
            try:
                entry = json.loads(line.strip())
                bssid = entry.get("bssid")
                if bssid:
                    # Keep only latest entry for each BSSID in THIS scan
                    networks[bssid] = entry
            except json.JSONDecodeError:
                continue
    return networks

def make_dashboard(networks):
    # Risk distribution with colors
    risk_counts = Counter([n.get("risk", "Unknown") for n in networks.values()])
    
    risk_colors = {
        "High": "red",
        "Medium": "yellow",
        "Low": "green",
        "Unknown": "dim"
    }
    
    risk_parts = []
    for risk, count in sorted(risk_counts.items(), key=lambda x: (x[0] != "High", x[0] != "Medium", x[0])):
        color = risk_colors.get(risk, "white")
        risk_parts.append(f"[{color}]⚠ {risk}: {count}[/]")
    
    risk_summary = "  ".join(risk_parts)

    # Table of networks with enhanced styling
    table = Table(
        title="📡 [bold cyan]Wi-Fi Security Analysis[/bold cyan]",
        show_header=True,
        header_style="bold magenta",
        show_lines=True,
        box=box.DOUBLE_EDGE,
        title_style="bold",
        border_style="bright_blue",
        expand=True,  # Expand to full terminal width
        padding=(0, 1),  # Reduce padding to fit more content
        collapse_padding=True  # Optimize space
    )
    
    table.add_column("SSID", style="cyan", no_wrap=False, min_width=20, max_width=30)
    table.add_column("BSSID", style="dim magenta", width=17, no_wrap=True)
    table.add_column("CH", justify="center", style="bright_yellow", width=4)
    table.add_column("Signal", justify="center", width=10)
    table.add_column("Security", style="green", min_width=12, max_width=20)
    table.add_column("Risk", justify="center", width=10)

    # Sort networks by risk (High first), then by signal strength
    risk_priority = {"High": 0, "Medium": 1, "Low": 2, "Unknown": 3}
    sorted_networks = sorted(
        networks.values(),
        key=lambda x: (risk_priority.get(x.get("risk", "Unknown"), 3), -(x.get("rssi", -100) or -100))
    )

    for net in sorted_networks:
        ssid = net.get("ssid") or "[dim]<Hidden>[/dim]"
        if len(ssid) > 24 and "[" not in ssid:
            ssid = ssid[:21] + "..."
        
        bssid = net.get("bssid", "")
        channel = str(net.get("channel", "?"))
        rssi = net.get("rssi", None)
        
        # Signal strength with color and bars
        if rssi:
            if rssi >= -50:
                signal = f"[green]{'█' * 4}[/green] {rssi}"
            elif rssi >= -60:
                signal = f"[yellow]{'█' * 3}[/yellow] {rssi}"
            elif rssi >= -70:
                signal = f"[orange1]{'█' * 2}[/orange1] {rssi}"
            else:
                signal = f"[red]█[/red] {rssi}"
        else:
            signal = "[dim]?[/dim]"
        
        security = net.get("security", "?")
        risk = net.get("risk", "Unknown")
        
        # Color-code risk
        risk_styled = f"[{risk_colors.get(risk, 'white')}]{risk}[/]"
        
        table.add_row(ssid, bssid, channel, signal, security, risk_styled)

    # Stats footer
    total_networks = len(networks)
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    layout = Panel(
        table,
        title=f"[bold white]🛡️  WiFi Security Dashboard  🛡️[/bold white]",
        subtitle=f"[dim]Networks: {total_networks} | Updated: {timestamp} | {risk_summary}[/dim]",
        border_style="bright_blue",
        box=box.DOUBLE_EDGE
    )
    return layout

def print_banner():
    """Display startup banner"""
    banner = """
[bold cyan]╔══════════════════════════════════════════════════════════╗
║                                                          ║
║        🛡️  WiFi Security Analyzer Dashboard  🛡️         ║
║                                                          ║
║           [yellow]Real-time Network Monitoring[/yellow]              ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝[/bold cyan]
"""
    console.print(banner)
    console.print(f"[dim]📂 Data source: {DATA_FILE}[/dim]")
    console.print("[dim]🔄 Refresh rate: 2 seconds[/dim]")
    console.print("[dim]⌨️  Press Ctrl+C to exit[/dim]\n")

def find_latest_scan_file():
    """Find the most recent wifi_scan_*.ndjson file"""
    import glob
    
    # Look for timestamped scan files in results directories
    scan_files = glob.glob("results/scan_*/wifi_scan_*.ndjson")
    
    if scan_files:
        # Return the most recently modified file
        latest = max(scan_files, key=lambda f: Path(f).stat().st_mtime)
        return Path(latest)
    
    return None

def main():
    global DATA_FILE
    
    # Parse command-line arguments
    parser = argparse.ArgumentParser(description="WiFi Security Analyzer - Live Dashboard")
    parser.add_argument("--scan-file", type=str, default=None,
                        help="Path to scan NDJSON file (auto-detects latest if not provided)")
    parser.add_argument("--keep-visible", action="store_true",
                        help="Show final results and exit (no auto-refresh)")
    args = parser.parse_args()
    
    # If no scan file specified, try to find the latest one
    if args.scan_file:
        DATA_FILE = Path(args.scan_file)
    else:
        latest = find_latest_scan_file()
        if latest:
            DATA_FILE = latest
            console.print(f"[cyan]📂 Auto-detected latest scan: {DATA_FILE}[/cyan]")
        else:
            DATA_FILE = Path("wifi_scan.ndjson")  # Fallback
    
    try:
        print_banner()
        
        # Check if data file exists
        if not DATA_FILE.exists():
            console.print(f"[bold red]❌ Error:[/] Data file '{DATA_FILE}' not found!")
            console.print("[yellow]💡 Tip:[/] Run wifi_analyzer.py to perform a scan first.")
            latest = find_latest_scan_file()
            if latest:
                console.print(f"[yellow]💡 Or try: python3 wifi_dashboard.py --scan-file {latest}[/yellow]")
            return
        
        console.print("[bold green]✓ Starting dashboard (full screen mode)...[/bold green]")
        console.print("[dim]Press Ctrl+C to exit[/dim]\n")
        time.sleep(1)
        
        # Use full screen mode with proper height
        with Live(refresh_per_second=2, console=console, screen=True, auto_refresh=True) as live:
            while True:
                networks = load_latest_networks()
                if networks:
                    live.update(make_dashboard(networks))
                else:
                    live.update(Panel(
                        "[yellow]⏳ Waiting for network data...\n\nRun the sniffer to start collecting data.[/yellow]",
                        title="[bold]No Data Available[/bold]",
                        border_style="yellow"
                    ))
                
                # If keep-visible mode, show once and exit
                if args.keep_visible and networks:
                    time.sleep(3)  # Give user time to see results
                    break
                    
                time.sleep(2)
                
    except KeyboardInterrupt:
        console.print("\n\n[bold yellow]👋 Dashboard stopped by user[/bold yellow]")
    except Exception as e:
        console.print(f"\n[bold red]❌ Error:[/] {str(e)}")

if __name__ == "__main__":
    main()
