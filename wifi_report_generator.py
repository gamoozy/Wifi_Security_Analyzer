#!/usr/bin/env python3
# ============================================================
# WiFi Security Analyzer - Report Generator
# Author: Group D - WiFi Security Analyzer Team
# Generates comprehensive PDF and HTML reports
# ============================================================

import json
import os
import sys
from datetime import datetime
from pathlib import Path
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Rectangle
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import numpy as np

# Configure matplotlib for professional output
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'Helvetica', 'DejaVu Sans']
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['xtick.labelsize'] = 10
plt.rcParams['ytick.labelsize'] = 10
plt.rcParams['legend.fontsize'] = 10
plt.rcParams['figure.titlesize'] = 16

# Try to import reportlab for PDF generation
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    print("⚠️  Warning: reportlab not installed. PDF generation disabled.")
    print("   Install with: pip install reportlab")

# ============================================================
# COLORS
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
# DATA LOADER
# ============================================================
class ReportData:
    """Load and manage scan data from multiple sources"""
    
    def __init__(self, pre_auth_file=None, post_auth_file=None, scan_file=None):
        self.pre_auth_data = []
        self.post_auth_data = {}
        self.timestamp = datetime.now()
        
        # Load pre-auth data (NDJSON from wifi_scan.ndjson)
        if scan_file and os.path.exists(scan_file):
            self.load_pre_auth_data(scan_file)
        
        # Load post-auth data (JSON)
        if post_auth_file and os.path.exists(post_auth_file):
            self.load_post_auth_data(post_auth_file)
    
    def load_pre_auth_data(self, filepath):
        """Load NDJSON pre-authentication scan data"""
        print(f"{Colors.CYAN}📂 Loading pre-auth data from {filepath}...{Colors.ENDC}")
        
        try:
            seen_bssids = {}
            with open(filepath, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        bssid = entry.get("bssid")
                        
                        # Keep only the latest entry for each BSSID
                        if bssid:
                            if bssid not in seen_bssids:
                                seen_bssids[bssid] = entry
                            else:
                                # Update if this entry is newer or has better signal
                                existing = seen_bssids[bssid]
                                if (entry.get("rssi") or -100) > (existing.get("rssi") or -100):
                                    seen_bssids[bssid] = entry
                    except json.JSONDecodeError:
                        continue
            
            self.pre_auth_data = list(seen_bssids.values())
            print(f"{Colors.GREEN}  ✓ Loaded {len(self.pre_auth_data)} unique networks{Colors.ENDC}")
            
        except Exception as e:
            print(f"{Colors.RED}  ❌ Error loading pre-auth data: {e}{Colors.ENDC}")
    
    def load_post_auth_data(self, filepath):
        """Load JSON post-authentication scan data"""
        print(f"{Colors.CYAN}📂 Loading post-auth data from {filepath}...{Colors.ENDC}")
        
        try:
            with open(filepath, 'r') as f:
                self.post_auth_data = json.load(f)
            
            device_count = len(self.post_auth_data.get("devices", []))
            print(f"{Colors.GREEN}  ✓ Loaded post-auth data ({device_count} devices){Colors.ENDC}")
            
        except Exception as e:
            print(f"{Colors.RED}  ❌ Error loading post-auth data: {e}{Colors.ENDC}")
    
    def get_risk_distribution(self):
        """Calculate risk distribution from pre-auth data"""
        risk_counts = {"High": 0, "Medium": 0, "Low": 0, "Unknown": 0}
        
        for network in self.pre_auth_data:
            risk = network.get("risk", "Unknown")
            risk_counts[risk] = risk_counts.get(risk, 0) + 1
        
        return risk_counts
    
    def get_channel_distribution(self):
        """Calculate channel usage distribution"""
        channel_counts = {}
        
        for network in self.pre_auth_data:
            channel = network.get("channel")
            if channel:
                channel_counts[channel] = channel_counts.get(channel, 0) + 1
        
        return dict(sorted(channel_counts.items()))
    
    def get_security_types(self):
        """Calculate security type distribution"""
        security_counts = {}
        
        for network in self.pre_auth_data:
            security = network.get("security", "Unknown")
            security_counts[security] = security_counts.get(security, 0) + 1
        
        return security_counts
    
    def get_statistics(self):
        """Calculate comprehensive network statistics"""
        if not self.pre_auth_data:
            return {}
        
        signals = [n.get("rssi", -100) for n in self.pre_auth_data if n.get("rssi")]
        channels = [n.get("channel") for n in self.pre_auth_data if n.get("channel")]
        
        stats = {
            "total_networks": len(self.pre_auth_data),
            "avg_signal": sum(signals) / len(signals) if signals else 0,
            "strongest_signal": max(signals) if signals else 0,
            "weakest_signal": min(signals) if signals else 0,
            "unique_channels": len(set(channels)) if channels else 0,
            "most_congested_channel": max(set(channels), key=channels.count) if channels else None,
            "hidden_networks": sum(1 for n in self.pre_auth_data if not n.get("ssid") or n.get("ssid") == "<Hidden>"),
        }
        
        return stats

# ============================================================
# CHART GENERATOR
# ============================================================
class ChartGenerator:
    """Generate charts and visualizations"""
    
    def __init__(self, output_dir="reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def generate_risk_pie_chart(self, risk_data, filename="risk_distribution.png"):
        """Generate enhanced risk distribution pie chart with formal styling"""
        print(f"{Colors.CYAN}📊 Generating risk distribution chart...{Colors.ENDC}")
        
        # Filter out zero values
        filtered_data = {k: v for k, v in risk_data.items() if v > 0}
        
        if not filtered_data:
            print(f"{Colors.YELLOW}  ⚠ No data to chart{Colors.ENDC}")
            return None
        
        labels = list(filtered_data.keys())
        sizes = list(filtered_data.values())
        total = sum(sizes)
        colors_map = {"High": "#d32f2f", "Medium": "#f57c00", "Low": "#388e3c", "Unknown": "#757575"}
        colors_list = [colors_map.get(label, "#757575") for label in labels]
        
        # Explode high-risk slice for emphasis
        explode = [0.1 if label == "High" else 0.02 for label in labels]
        
        fig, ax = plt.subplots(figsize=(10, 7), facecolor='white')
        wedges, texts, autotexts = ax.pie(
            sizes, labels=labels, colors=colors_list, autopct='%1.1f%%',
            startangle=90, explode=explode,
            textprops={'fontsize': 12, 'weight': 'bold', 'color': 'white'},
            shadow=True, wedgeprops={'edgecolor': 'white', 'linewidth': 2}
        )
        
        # Enhance autotext (percentage labels)
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontsize(13)
            autotext.set_weight('bold')
        
        # Add legend with counts
        legend_labels = [f'{label}: {count} ({count/total*100:.1f}%)' for label, count in zip(labels, sizes)]
        ax.legend(legend_labels, loc='center left', bbox_to_anchor=(1, 0, 0.5, 1), frameon=True, fancybox=True)
        
        ax.set_title('Network Risk Distribution Analysis', fontsize=18, weight='bold', pad=25, family='sans-serif')
        
        # Equal aspect ratio ensures that pie is drawn as a circle
        ax.axis('equal')
        
        filepath = self.output_dir / filename
        plt.tight_layout()
        plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        print(f"{Colors.GREEN}  ✓ Saved to {filepath}{Colors.ENDC}")
        return str(filepath)
    
    def generate_channel_bar_chart(self, channel_data, filename="channel_distribution.png"):
        """Generate enhanced channel usage bar chart with congestion analysis"""
        print(f"{Colors.CYAN}📊 Generating channel distribution chart...{Colors.ENDC}")
        
        if not channel_data:
            print(f"{Colors.YELLOW}  ⚠ No data to chart{Colors.ENDC}")
            return None
        
        channels = list(channel_data.keys())
        counts = list(channel_data.values())
        max_count = max(counts) if counts else 1
        
        # Color bars based on congestion level
        colors_list = []
        for count in counts:
            if count >= max_count * 0.7:
                colors_list.append('#d32f2f')  # High congestion - red
            elif count >= max_count * 0.4:
                colors_list.append('#f57c00')  # Medium congestion - orange
            else:
                colors_list.append('#388e3c')  # Low congestion - green
        
        fig, ax = plt.subplots(figsize=(14, 7), facecolor='white')
        bars = ax.bar(channels, counts, color=colors_list, alpha=0.8, edgecolor='black', linewidth=1.2)
        
        ax.set_xlabel('Channel Number', fontsize=13, weight='bold', family='sans-serif')
        ax.set_ylabel('Number of Networks', fontsize=13, weight='bold', family='sans-serif')
        ax.set_title('Wi-Fi Channel Congestion Analysis', fontsize=18, weight='bold', pad=25, family='sans-serif')
        ax.grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.8)
        ax.set_axisbelow(True)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{int(height)}', ha='center', va='bottom', fontsize=11, weight='bold')
        
        # Add congestion threshold lines
        if max_count > 0:
            ax.axhline(y=max_count * 0.7, color='red', linestyle=':', linewidth=2, alpha=0.6, label='High Congestion')
            ax.axhline(y=max_count * 0.4, color='orange', linestyle=':', linewidth=2, alpha=0.6, label='Medium Congestion')
        
        # Find recommended channels (least congested)
        if channels and counts:
            min_count = min(counts)
            recommended = [ch for ch, cnt in zip(channels, counts) if cnt == min_count]
            if recommended:
                rec_text = f"Recommended Channels: {', '.join(map(str, recommended[:3]))}"
                ax.text(0.02, 0.98, rec_text, transform=ax.transAxes,
                       fontsize=11, weight='bold', va='top',
                       bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
        
        ax.legend(loc='upper right', frameon=True, fancybox=True)
        
        filepath = self.output_dir / filename
        plt.tight_layout()
        plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        print(f"{Colors.GREEN}  ✓ Saved to {filepath}{Colors.ENDC}")
        return str(filepath)
    
    def generate_security_bar_chart(self, security_data, filename="security_types.png"):
        """Generate enhanced security types bar chart with security assessment"""
        print(f"{Colors.CYAN}📊 Generating security types chart...{Colors.ENDC}")
        
        if not security_data:
            print(f"{Colors.YELLOW}  ⚠ No data to chart{Colors.ENDC}")
            return None
        
        # Sort by count descending
        sorted_data = dict(sorted(security_data.items(), key=lambda x: x[1], reverse=True))
        
        labels = list(sorted_data.keys())
        counts = list(sorted_data.values())
        total = sum(counts)
        
        # Color code by security level with professional palette
        color_map = {
            "Open": "#c62828",
            "WEP": "#c62828",
            "WEP/Unknown-Encrypted": "#c62828",
            "WPA": "#f57c00",
            "WPA2/RSN": "#388e3c",
            "WPA3": "#1b5e20",
            "Unknown": "#757575"
        }
        colors_list = [color_map.get(label, "#1976d2") for label in labels]
        
        fig, ax = plt.subplots(figsize=(12, 7), facecolor='white')
        bars = ax.barh(labels, counts, color=colors_list, alpha=0.85, edgecolor='black', linewidth=1.5)
        
        ax.set_xlabel('Number of Networks', fontsize=13, weight='bold', family='sans-serif')
        ax.set_ylabel('Security Protocol', fontsize=13, weight='bold', family='sans-serif')
        ax.set_title('Network Security Protocol Distribution', fontsize=18, weight='bold', pad=25, family='sans-serif')
        ax.grid(axis='x', alpha=0.3, linestyle='--', linewidth=0.8)
        ax.set_axisbelow(True)
        
        # Add value labels with percentage
        for bar, count in zip(bars, counts):
            width = bar.get_width()
            percentage = (count / total) * 100
            ax.text(width, bar.get_y() + bar.get_height()/2.,
                   f' {int(width)} ({percentage:.1f}%)', ha='left', va='center', 
                   fontsize=11, weight='bold')
        
        # Calculate security score
        insecure_count = sum(counts[i] for i, label in enumerate(labels) if label in ["Open", "WEP", "WEP/Unknown-Encrypted"])
        secure_count = sum(counts[i] for i, label in enumerate(labels) if label in ["WPA2/RSN", "WPA3"])
        score_text = f"Security Score: {secure_count}/{total} networks secure ({secure_count/total*100:.1f}%)"
        
        if insecure_count > 0:
            score_text += f"\n⚠ {insecure_count} insecure networks detected"
            box_color = '#ffebee'
        else:
            score_text += "\n✓ No insecure networks detected"
            box_color = '#e8f5e9'
        
        ax.text(0.98, 0.02, score_text, transform=ax.transAxes,
               fontsize=11, weight='bold', ha='right', va='bottom',
               bbox=dict(boxstyle='round', facecolor=box_color, alpha=0.9, edgecolor='black', linewidth=1.5))
        
        filepath = self.output_dir / filename
        plt.tight_layout()
        plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        print(f"{Colors.GREEN}  ✓ Saved to {filepath}{Colors.ENDC}")
        return str(filepath)
    
    def generate_timeline_chart(self, data, filename="scan_timeline.png"):
        """Generate enhanced timeline of scan activity with statistical annotations"""
        print(f"{Colors.CYAN}📊 Generating timeline chart...{Colors.ENDC}")

        from datetime import datetime

        if not data.pre_auth_data:
            print(f"{Colors.YELLOW}  ⚠ No timestamp data to chart{Colors.ENDC}")
            return None

        buckets = {}
        for entry in data.pre_auth_data:
            ts = entry.get("ts")
            if not ts:
                continue
            try:
                dt = datetime.fromisoformat(ts)
                minute = dt.replace(second=0, microsecond=0)
                buckets[minute] = buckets.get(minute, 0) + 1
            except Exception:
                continue

        if not buckets:
            print(f"{Colors.YELLOW}  ⚠ No valid timestamps parsed for timeline{Colors.ENDC}")
            return None

        times = sorted(buckets.keys())
        counts = [buckets[t] for t in times]
        avg_count = sum(counts) / len(counts)
        max_count = max(counts)
        peak_time = times[counts.index(max_count)]

        fig, ax = plt.subplots(figsize=(14, 6), facecolor='white')
        
        # Plot main line with markers
        ax.plot(times, counts, marker='o', color="#1976d2", linewidth=2.5, alpha=0.9, 
               markersize=6, markerfacecolor='#1976d2', markeredgecolor='white', markeredgewidth=1.5,
               label='Networks Discovered')
        ax.fill_between(times, counts, alpha=0.2, color="#1976d2")
        
        # Add average line
        ax.axhline(y=avg_count, color='#f57c00', linestyle='--', linewidth=2, alpha=0.7,
                  label=f'Average: {avg_count:.1f} networks/min')
        
        # Highlight peak
        ax.plot(peak_time, max_count, marker='*', color='#d32f2f', markersize=20, 
               markeredgecolor='black', markeredgewidth=1.5, label=f'Peak: {max_count} networks')
        
        ax.set_xlabel('Time (HH:MM)', fontsize=13, weight='bold', family='sans-serif')
        ax.set_ylabel('Networks Observed', fontsize=13, weight='bold', family='sans-serif')
        ax.set_title('Network Discovery Timeline Analysis', fontsize=18, weight='bold', pad=25, family='sans-serif')
        ax.grid(alpha=0.3, linestyle='--', linewidth=0.8)
        ax.set_axisbelow(True)

        # Mark post-auth scan start if present
        post_ts = data.post_auth_data.get("timestamp") if getattr(data, "post_auth_data", None) else None
        if post_ts:
            try:
                post_dt = datetime.fromisoformat(post_ts)
                ax.axvline(post_dt, color='#388e3c', linestyle='-.', linewidth=2.5, 
                          label='Post-Auth Scan Started')
            except Exception:
                pass
        
        # Add statistics box
        total_networks = sum(counts)
        duration = (times[-1] - times[0]).total_seconds() / 60 if len(times) > 1 else 0
        stats_text = f"Total Networks: {total_networks}\nDuration: {duration:.1f} min\nDiscovery Rate: {total_networks/max(duration, 1):.1f} nets/min"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
               fontsize=10, weight='bold', va='top',
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.9, edgecolor='black', linewidth=1.5))
        
        ax.legend(loc='upper right', frameon=True, fancybox=True, shadow=True)

        fig.autofmt_xdate(rotation=45)
        filepath = self.output_dir / filename
        plt.tight_layout()
        plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        print(f"{Colors.GREEN}  ✓ Saved to {filepath}{Colors.ENDC}")
        return str(filepath)
    
    def generate_signal_strength_chart(self, data, filename="signal_strength.png"):
        """Generate signal strength distribution chart"""
        print(f"{Colors.CYAN}📊 Generating signal strength chart...{Colors.ENDC}")
        
        if not data.pre_auth_data:
            print(f"{Colors.YELLOW}  ⚠ No signal data to chart{Colors.ENDC}")
            return None
        
        # Extract signal strengths and categorize
        signals = []
        ssids = []
        for entry in data.pre_auth_data:
            rssi = entry.get("rssi")
            if rssi and isinstance(rssi, (int, float)):
                signals.append(rssi)
                ssid = entry.get("ssid", "<Hidden>")
                ssids.append(ssid[:20] if len(ssid) > 20 else ssid)
        
        if not signals:
            print(f"{Colors.YELLOW}  ⚠ No valid signal data{Colors.ENDC}")
            return None
        
        # Sort by signal strength
        sorted_data = sorted(zip(signals, ssids), reverse=True)[:20]  # Top 20
        signals, ssids = zip(*sorted_data)
        
        # Color based on signal quality
        colors_list = []
        for sig in signals:
            if sig >= -50:
                colors_list.append('#1b5e20')  # Excellent
            elif sig >= -60:
                colors_list.append('#388e3c')  # Good
            elif sig >= -70:
                colors_list.append('#f57c00')  # Fair
            else:
                colors_list.append('#c62828')  # Poor
        
        fig, ax = plt.subplots(figsize=(12, 8), facecolor='white')
        bars = ax.barh(range(len(ssids)), signals, color=colors_list, alpha=0.85, 
                      edgecolor='black', linewidth=1.2)
        
        ax.set_yticks(range(len(ssids)))
        ax.set_yticklabels(ssids, fontsize=10)
        ax.set_xlabel('Signal Strength (dBm)', fontsize=13, weight='bold', family='sans-serif')
        ax.set_ylabel('Network SSID', fontsize=13, weight='bold', family='sans-serif')
        ax.set_title('Network Signal Strength Analysis (Top 20)', fontsize=18, weight='bold', 
                    pad=25, family='sans-serif')
        ax.grid(axis='x', alpha=0.3, linestyle='--', linewidth=0.8)
        ax.set_axisbelow(True)
        
        # Add value labels
        for i, (bar, sig) in enumerate(zip(bars, signals)):
            width = bar.get_width()
            ax.text(width - 2, bar.get_y() + bar.get_height()/2.,
                   f'{int(sig)} dBm', ha='right', va='center', 
                   fontsize=9, weight='bold', color='white')
        
        # Add signal quality legend
        from matplotlib.patches import Rectangle
        legend_elements = [
            Rectangle((0,0),1,1, fc='#1b5e20', label='Excellent (-50 dBm or better)'),
            Rectangle((0,0),1,1, fc='#388e3c', label='Good (-50 to -60 dBm)'),
            Rectangle((0,0),1,1, fc='#f57c00', label='Fair (-60 to -70 dBm)'),
            Rectangle((0,0),1,1, fc='#c62828', label='Poor (below -70 dBm)')
        ]
        ax.legend(handles=legend_elements, loc='lower right', frameon=True, 
                 fancybox=True, shadow=True, fontsize=10)
        
        # Add reference lines
        ax.axvline(-50, color='green', linestyle=':', linewidth=1.5, alpha=0.5)
        ax.axvline(-60, color='orange', linestyle=':', linewidth=1.5, alpha=0.5)
        ax.axvline(-70, color='red', linestyle=':', linewidth=1.5, alpha=0.5)
        
        filepath = self.output_dir / filename
        plt.tight_layout()
        plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        print(f"{Colors.GREEN}  ✓ Saved to {filepath}{Colors.ENDC}")
        return str(filepath)

# ============================================================
# HTML REPORT GENERATOR
# ============================================================
class HTMLReportGenerator:
    """Generate HTML reports"""
    
    def __init__(self, data, charts):
        self.data = data
        self.charts = charts
    
    def generate(self, output_file="wifi_security_report.html"):
        """Generate complete HTML report"""
        print(f"{Colors.CYAN}📄 Generating HTML report...{Colors.ENDC}")
        
        html = self._generate_html()
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(html)
            print(f"{Colors.GREEN}  ✓ HTML report saved to {output_file}{Colors.ENDC}")
            # Print clickable file URL
            import os
            full_path = os.path.abspath(output_file)
            print(f"{Colors.CYAN}  🔗 file://{full_path}{Colors.ENDC}")
            return output_file
        except Exception as e:
            print(f"{Colors.RED}  ❌ Error saving HTML report: {e}{Colors.ENDC}")
            return None
    
    def _generate_html(self):
        """Generate HTML content"""
        
        risk_dist = self.data.get_risk_distribution()
        total_networks = sum(risk_dist.values())
        high_risk = risk_dist.get("High", 0)
        post = self.data.post_auth_data or {}
        post_devices = len(post.get("devices", [])) if isinstance(post, dict) else 0
        post_vulns = post.get("vulnerabilities", []) if isinstance(post, dict) else []
        post_high = sum(1 for v in post_vulns if v.get("severity") == "High")
        post_med = sum(1 for v in post_vulns if v.get("severity") == "Medium")
        gateway_http = bool(post.get("gateway_info", {}).get("http_service")) if isinstance(post, dict) else False
        dns_issues = len(post.get("dns_info", {}).get("issues", [])) if isinstance(post, dict) else 0
        
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>WiFi Security Analysis Report</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #1a237e 0%, #0d47a1 50%, #01579b 100%);
            color: white;
            padding: 50px 40px;
            text-align: center;
            border-bottom: 5px solid #ffc107;
        }}
        
        .header h1 {{
            font-size: 3em;
            margin-bottom: 15px;
            text-shadow: 3px 3px 6px rgba(0,0,0,0.4);
            letter-spacing: 1px;
        }}
        
        .header p {{
            font-size: 1.2em;
            opacity: 0.95;
            margin: 8px 0;
        }}
        
        .header .subtitle {{
            font-size: 1em;
            opacity: 0.85;
            font-style: italic;
            margin-top: 15px;
        }}
        
        .content {{
            padding: 40px;
        }}
        
        .section {{
            margin-bottom: 40px;
        }}
        
        .section-title {{
            font-size: 2em;
            color: #0d47a1;
            margin-bottom: 25px;
            padding-bottom: 15px;
            border-bottom: 4px solid #0d47a1;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        
        .subsection-title {{
            font-size: 1.4em;
            color: #1976d2;
            margin: 25px 0 15px 0;
            padding-bottom: 8px;
            border-bottom: 2px solid #bbdefb;
            font-weight: 600;
        }}
        
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .summary-card {{
            background: linear-gradient(135deg, #1976d2 0%, #0d47a1 100%);
            color: white;
            padding: 30px 25px;
            border-radius: 12px;
            text-align: center;
            box-shadow: 0 6px 12px rgba(0,0,0,0.15);
            transition: transform 0.3s ease;
            border: 2px solid rgba(255,255,255,0.2);
        }}
        
        .summary-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 8px 16px rgba(0,0,0,0.25);
        }}
        
        .summary-card h3 {{
            font-size: 3em;
            margin-bottom: 12px;
            font-weight: 700;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        
        .summary-card p {{
            font-size: 1.05em;
            opacity: 0.95;
            font-weight: 500;
        }}
        
        .risk-high {{
            background: linear-gradient(135deg, #c62828 0%, #b71c1c 100%) !important;
        }}
        
        .risk-medium {{
            background: linear-gradient(135deg, #f57c00 0%, #e65100 100%) !important;
        }}
        
        .risk-low {{
            background: linear-gradient(135deg, #388e3c 0%, #2e7d32 100%) !important;
        }}
        
        .info-card {{
            background: linear-gradient(135deg, #0288d1 0%, #0277bd 100%) !important;
        }}
        
        .charts {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 30px;
            margin: 30px 0;
        }}
        
        .chart-container {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        
        .chart-container img {{
            width: 100%;
            height: auto;
            border-radius: 5px;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            background: white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        
        th {{
            background: linear-gradient(135deg, #1976d2 0%, #0d47a1 100%);
            color: white;
            padding: 18px 15px;
            text-align: left;
            font-weight: 700;
            font-size: 1.05em;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            border-bottom: 3px solid #ffc107;
        }}
        
        td {{
            padding: 14px 15px;
            border-bottom: 1px solid #e0e0e0;
            font-size: 0.95em;
        }}
        
        tr:nth-child(even) {{
            background: #f8f9fa;
        }}
        
        tr:hover {{
            background: #e3f2fd;
            transition: background 0.3s ease;
        }}
        
        .badge {{
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: bold;
            color: white;
        }}
        
        .badge-high {{ background: #ff4444; }}
        .badge-medium {{ background: #ffbb33; }}
        .badge-low {{ background: #00C851; }}
        .badge-unknown {{ background: #9e9e9e; }}
        
        .vulnerability-card {{
            background: #fff9e6;
            border-left: 6px solid #f57c00;
            padding: 20px;
            margin: 15px 0;
            border-radius: 8px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.1);
            transition: all 0.3s ease;
        }}
        
        .vulnerability-card:hover {{
            box-shadow: 0 4px 12px rgba(0,0,0,0.2);
            transform: translateX(5px);
        }}
        
        .vulnerability-card.high {{
            background: #ffebee;
            border-color: #c62828;
        }}
        
        .vulnerability-card.medium {{
            background: #fff3e0;
            border-color: #f57c00;
        }}
        
        .vulnerability-card.low {{
            background: #e8f5e9;
            border-color: #388e3c;
        }}
        
        .info-box {{
            background: #e3f2fd;
            border-left: 6px solid #1976d2;
            padding: 20px;
            margin: 20px 0;
            border-radius: 8px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.1);
        }}
        
        .warning-box {{
            background: #fff3e0;
            border-left: 6px solid #f57c00;
            padding: 20px;
            margin: 20px 0;
            border-radius: 8px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.1);
        }}
        
        .success-box {{
            background: #e8f5e9;
            border-left: 6px solid #388e3c;
            padding: 20px;
            margin: 20px 0;
            border-radius: 8px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.1);
        }}
        
        .footer {{
            background: #f8f9fa;
            padding: 30px;
            text-align: center;
            color: #666;
            border-top: 1px solid #e0e0e0;
        }}
        
        @media print {{
            body {{
                background: white;
                padding: 0;
            }}
            .container {{
                box-shadow: none;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🛡️ WiFi Security Analysis Report</h1>
            <p><strong>Comprehensive Network Security Assessment</strong></p>
            <p>Generated: {self.data.timestamp.strftime('%B %d, %Y at %H:%M:%S')}</p>
            <p class="subtitle">Professional Network Analysis · Educational Use Only</p>
        </div>
        
        <div class="content">
            <!-- Executive Summary -->
            <div class="section">
                <h2 class="section-title">Executive Summary</h2>
                <div class="summary-grid">
                    <div class="summary-card">
                        <h3>{total_networks}</h3>
                        <p>Networks Detected</p>
                    </div>
                    <div class="summary-card risk-high">
                        <h3>{high_risk}</h3>
                        <p>High-Risk Networks</p>
                    </div>
                    <div class="summary-card risk-medium">
                        <h3>{risk_dist.get('Medium', 0)}</h3>
                        <p>Medium-Risk Networks</p>
                    </div>
                    <div class="summary-card risk-low">
                        <h3>{risk_dist.get('Low', 0)}</h3>
                        <p>Low-Risk Networks</p>
                    </div>
                    <div class="summary-card info-card">
                        <h3>{post_devices}</h3>
                        <p>Connected Devices</p>
                    </div>
                    <div class="summary-card risk-high">
                        <h3>{post_high + post_med}</h3>
                        <p>Total Vulnerabilities</p>
                    </div>
                </div>
                
                <div class="info-box">
                    <h3 style="margin-top: 0; color: #1976d2;">📊 Assessment Summary</h3>
                    <p><strong>Risk Assessment:</strong> {high_risk} high-risk networks detected out of {total_networks} total networks ({high_risk/max(total_networks, 1)*100:.1f}% high-risk).</p>
                    <p><strong>Security Posture:</strong> {'Critical security concerns identified. Immediate action recommended.' if high_risk > total_networks * 0.2 else 'Security posture is acceptable but improvements possible.' if high_risk > 0 else 'Good security posture maintained across discovered networks.'}</p>
                    <p><strong>Post-Authentication:</strong> {f'{post_devices} devices analyzed with {post_high} high-severity and {post_med} medium-severity vulnerabilities discovered.' if post_devices > 0 else 'Post-authentication analysis not performed.'}</p>
                </div>
            </div>
            
            <!-- Network Statistics -->
            <div class="section">
                <h2 class="section-title">📈 Network Statistics</h2>
                {self._generate_statistics_section()}
            </div>
            
            <!-- Visualizations -->
            <div class="section">
                <h2 class="section-title">📈 Security Analysis Visualizations</h2>
                <div class="charts">
                    {self._generate_chart_html(self.charts.get('risk'), 'Risk Distribution Analysis')}
                    {self._generate_chart_html(self.charts.get('security'), 'Security Protocol Distribution')}
                    {self._generate_chart_html(self.charts.get('channel'), 'Channel Congestion Analysis')}
                    {self._generate_chart_html(self.charts.get('signal'), 'Signal Strength Analysis')}
                    {self._generate_chart_html(self.charts.get('timeline'), 'Network Discovery Timeline')}
                </div>
            </div>
            
            <!-- Detected Networks -->
            <div class="section">
                <h2 class="section-title">🌐 Detected Networks</h2>
                <p style="color: #666; margin-bottom: 20px; font-size: 1.05em;">
                    <strong>Total Networks Discovered:</strong> {total_networks} | 
                    <strong>Unique BSSIDs:</strong> {len(self.data.pre_auth_data)} | 
                    <strong>Analysis Method:</strong> Passive beacon monitoring
                </p>
                {self._generate_networks_table()}
            </div>
            
            <!-- Post-Authentication Analysis -->
            {self._generate_postauth_section()}
            
            <!-- Vulnerabilities -->
            {self._generate_vulnerabilities_section()}
            
            <!-- Recommendations -->
            {self._generate_recommendations_section()}
        </div>
        
        <div class="footer">
            <p style="font-size: 1.2em; margin-bottom: 15px;"><strong>WiFi Security Analyzer v1.0</strong></p>
            <p style="margin: 8px 0;"><strong>Development Team:</strong> Group D - CPS Security Research</p>
            <p style="margin: 8px 0;"><strong>Purpose:</strong> Educational Network Security Assessment Tool</p>
            <p style="margin: 8px 0;"><strong>Report Generated:</strong> {self.data.timestamp.strftime('%B %d, %Y at %H:%M:%S')}</p>
            <hr style="margin: 20px auto; width: 50%; border: none; border-top: 2px solid #ddd;">
            <p style="color: #c62828; font-weight: bold; margin-top: 15px;">
                ⚠️ LEGAL DISCLAIMER
            </p>
            <p style="font-size: 0.9em; color: #666; max-width: 800px; margin: 10px auto; line-height: 1.6;">
                This report is for authorized educational and security assessment purposes only. 
                Unauthorized network scanning, penetration testing, or exploitation of discovered vulnerabilities 
                may violate local, state, and federal laws. Users are responsible for ensuring compliance with all 
                applicable laws and obtaining proper authorization before conducting security assessments.
            </p>
            <p style="font-size: 0.85em; color: #999; margin-top: 15px;">
                © 2025 WiFi Security Analyzer Team. All rights reserved.
            </p>
        </div>
    </div>
</body>
</html>
"""
        return html
    
    def _generate_chart_html(self, chart_path, title):
        """Generate HTML for a chart with embedded base64 image"""
        if chart_path and os.path.exists(chart_path):
            try:
                import base64
                with open(chart_path, 'rb') as img_file:
                    img_data = base64.b64encode(img_file.read()).decode('utf-8')
                    return f"""
                <div class="chart-container">
                    <h3 style="margin-bottom: 15px; color: #1976d2; font-size: 1.1em;">{title}</h3>
                    <img src="data:image/png;base64,{img_data}" alt="{title}" style="max-width: 100%; height: auto;">
                </div>
            """
            except Exception as e:
                print(f"{Colors.YELLOW}  ⚠ Could not embed {chart_path}: {e}{Colors.ENDC}")
                return f"""
                <div class="chart-container">
                    <h3 style="margin-bottom: 15px; color: #1976d2; font-size: 1.1em;">{title}</h3>
                    <p style="color: #f57c00;">Chart image could not be embedded</p>
                </div>
            """
        return ""
    
    def _generate_statistics_section(self):
        """Generate detailed statistics section"""
        stats = self.data.get_statistics()
        
        if not stats:
            return "<p>No statistics available.</p>"
        
        channel_data = self.data.get_channel_distribution()
        security_data = self.data.get_security_types()
        
        # Calculate additional metrics
        total = stats.get("total_networks", 0)
        hidden = stats.get("hidden_networks", 0)
        visible = total - hidden
        
        # Security breakdown
        secure_protocols = sum(security_data.get(proto, 0) for proto in ["WPA2/RSN", "WPA3"])
        insecure_protocols = sum(security_data.get(proto, 0) for proto in ["Open", "WEP", "WEP/Unknown-Encrypted"])
        
        return f"""
            <div class="summary-grid" style="grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));">
                <div class="info-box">
                    <h4 style="color: #1976d2; margin-top: 0;">📡 Signal Analysis</h4>
                    <p><strong>Average Signal:</strong> {stats.get('avg_signal', 0):.1f} dBm</p>
                    <p><strong>Strongest Signal:</strong> {stats.get('strongest_signal', 0)} dBm</p>
                    <p><strong>Weakest Signal:</strong> {stats.get('weakest_signal', 0)} dBm</p>
                    <p><strong>Signal Range:</strong> {abs(stats.get('strongest_signal', 0) - stats.get('weakest_signal', 0))} dB</p>
                </div>
                
                <div class="info-box">
                    <h4 style="color: #1976d2; margin-top: 0;">📻 Channel Analysis</h4>
                    <p><strong>Unique Channels:</strong> {stats.get('unique_channels', 0)}</p>
                    <p><strong>Most Congested:</strong> Channel {stats.get('most_congested_channel', 'N/A')}</p>
                    <p><strong>Congestion Level:</strong> {channel_data.get(stats.get('most_congested_channel'), 0) if stats.get('most_congested_channel') else 0} networks</p>
                    <p><strong>Avg per Channel:</strong> {total / max(stats.get('unique_channels', 1), 1):.1f} networks</p>
                </div>
                
                <div class="info-box">
                    <h4 style="color: #1976d2; margin-top: 0;">🔐 Security Analysis</h4>
                    <p><strong>Secure Networks:</strong> {secure_protocols} ({secure_protocols/max(total, 1)*100:.1f}%)</p>
                    <p><strong>Insecure Networks:</strong> {insecure_protocols} ({insecure_protocols/max(total, 1)*100:.1f}%)</p>
                    <p><strong>Visibility:</strong> {visible} visible, {hidden} hidden</p>
                    <p><strong>Security Score:</strong> {(secure_protocols/max(total, 1)*100):.0f}/100</p>
                </div>
            </div>
            
            <div class="{'warning-box' if insecure_protocols > 0 else 'success-box'}" style="margin-top: 25px;">
                <h4 style="margin-top: 0;">{'⚠️ Security Concerns' if insecure_protocols > 0 else '✓ Security Assessment'}</h4>
                <p>{f'{insecure_protocols} insecure networks detected using outdated or no encryption. These networks pose significant security risks and should be avoided or upgraded.' if insecure_protocols > 0 else 'All detected networks utilize modern security protocols. No critical security concerns identified in the pre-authentication scan.'}</p>
                <p><strong>Recommended Action:</strong> {f'Avoid connecting to insecure networks. Contact network administrators to implement WPA2 or WPA3 encryption.' if insecure_protocols > 0 else 'Continue monitoring network security posture and ensure all devices maintain updated security configurations.'}</p>
            </div>
        """
    
    def _generate_networks_table(self):
        """Generate HTML table of detected networks"""
        if not self.data.pre_auth_data:
            return "<p>No network data available.</p>"
        
        # Sort by risk (High first) and then by signal strength
        risk_priority = {"High": 0, "Medium": 1, "Low": 2, "Unknown": 3}
        sorted_networks = sorted(
            self.data.pre_auth_data,
            key=lambda x: (risk_priority.get(x.get("risk", "Unknown"), 3), -(x.get("rssi", -100) or -100))
        )
        
        rows = ""
        for net in sorted_networks[:50]:  # Limit to top 50
            ssid = net.get("ssid", "<Hidden>")
            bssid = net.get("bssid", "N/A")
            channel = net.get("channel", "?")
            rssi = net.get("rssi", "?")
            security = net.get("security", "Unknown")
            risk = net.get("risk", "Unknown")
            
            risk_badge = f'<span class="badge badge-{risk.lower()}">{risk}</span>'
            
            rows += f"""
                <tr>
                    <td>{ssid}</td>
                    <td><code>{bssid}</code></td>
                    <td>{channel}</td>
                    <td>{rssi} dBm</td>
                    <td>{security}</td>
                    <td>{risk_badge}</td>
                </tr>
            """
        
        return f"""
            <table>
                <thead>
                    <tr>
                        <th>SSID</th>
                        <th>BSSID</th>
                        <th>Channel</th>
                        <th>Signal</th>
                        <th>Security</th>
                        <th>Risk</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        """
    
    def _generate_postauth_section(self):
        """Generate post-authentication analysis section"""
        if not self.data.post_auth_data:
            return ""
        
        conn_info = self.data.post_auth_data.get("connection_info", {})
        devices = self.data.post_auth_data.get("devices", [])
        
        device_rows = ""
        for dev in devices:
            open_ports = dev.get('open_ports', [])
            port_count = len(open_ports)
            services = ', '.join([str(p) for p in open_ports[:5]]) if open_ports else 'None'
            if len(open_ports) > 5:
                services += f' +{len(open_ports) - 5} more'
            
            device_rows += f"""
                <tr>
                    <td><code>{dev.get('ip', 'N/A')}</code></td>
                    <td><code>{dev.get('mac', 'N/A')}</code></td>
                    <td>{dev.get('vendor', 'Unknown')}</td>
                    <td>{dev.get('hostname', 'Unknown')}</td>
                    <td><span class="badge {'badge-high' if port_count > 5 else 'badge-medium' if port_count > 0 else 'badge-low'}">{port_count}</span></td>
                    <td style="font-size: 0.9em;"><code>{services}</code></td>
                </tr>
            """
        
        gateway_info = self.data.post_auth_data.get("gateway_info", {})
        dns_info = self.data.post_auth_data.get("dns_info", {})
        
        return f"""
            <div class="section">
                <h2 class="section-title">🔍 Post-Authentication Analysis</h2>
                
                <div class="info-box">
                    <h3 class="subsection-title" style="border: none; margin-top: 0;">Network Connection Details</h3>
                    <p><strong>Target SSID:</strong> {self.data.post_auth_data.get('ssid', 'N/A')}</p>
                    <p><strong>Local IP Address:</strong> <code>{conn_info.get('ip_address', 'N/A')}</code></p>
                    <p><strong>Subnet Mask:</strong> <code>{conn_info.get('netmask', 'N/A')}</code></p>
                    <p><strong>Gateway Address:</strong> <code>{conn_info.get('gateway', 'N/A')}</code></p>
                    <p><strong>DNS Servers:</strong> <code>{', '.join(conn_info.get('dns_servers', ['N/A']))}</code></p>
                    <p><strong>Connection Status:</strong> <span style="color: #388e3c; font-weight: bold;">✓ Successfully Connected</span></p>
                </div>
                
                <h3 class="subsection-title">Gateway Analysis</h3>
                <div class="{'warning-box' if gateway_info.get('http_service') else 'info-box'}">
                    <p><strong>Gateway IP:</strong> <code>{gateway_info.get('ip', 'N/A')}</code></p>
                    <p><strong>Gateway MAC:</strong> <code>{gateway_info.get('mac', 'N/A')}</code></p>
                    <p><strong>Vendor:</strong> {gateway_info.get('vendor', 'Unknown')}</p>
                    <p><strong>HTTP Service Detected:</strong> {'⚠️ Yes - Potential admin interface exposed' if gateway_info.get('http_service') else '✓ No'}</p>
                </div>
                
                <h3 class="subsection-title">DNS Configuration</h3>
                <div class="{'warning-box' if dns_info.get('issues') else 'success-box'}">
                    <p><strong>Primary DNS:</strong> <code>{dns_info.get('primary', 'N/A')}</code></p>
                    <p><strong>Secondary DNS:</strong> <code>{dns_info.get('secondary', 'N/A')}</code></p>
                    <p><strong>DNS Issues:</strong> {len(dns_info.get('issues', []))} detected</p>
                    {('<ul>' + ''.join([f'<li>{issue}</li>' for issue in dns_info.get('issues', [])]) + '</ul>') if dns_info.get('issues') else '<p style="color: #388e3c;">✓ DNS configuration appears normal</p>'}
                </div>
                
                <h3 class="subsection-title">Connected Devices Discovery</h3>
                <p style="color: #666; margin-bottom: 15px;">
                    <strong>Discovery Method:</strong> ARP Scanning | 
                    <strong>Total Devices:</strong> {len(devices)} | 
                    <strong>Active Hosts:</strong> {sum(1 for d in devices if d.get('open_ports'))}
                </p>
                <table>
                    <thead>
                        <tr>
                            <th>IP Address</th>
                            <th>MAC Address</th>
                            <th>Vendor</th>
                            <th>Hostname</th>
                            <th>Open Ports</th>
                            <th>Services</th>
                        </tr>
                    </thead>
                    <tbody>
                        {device_rows}
                    </tbody>
                </table>
            </div>
        """
    
    def _generate_vulnerabilities_section(self):
        """Generate vulnerabilities section"""
        if not self.data.post_auth_data:
            return ""
        
        vulns = self.data.post_auth_data.get("vulnerabilities", [])
        
        if not vulns:
            return """
                <div class="section">
                    <h2 class="section-title">🔒 Vulnerability Assessment</h2>
                    <div class="success-box">
                        <h3 style="color: #388e3c; margin-top: 0;">✓ No Critical Vulnerabilities Detected</h3>
                        <p>The post-authentication security assessment did not identify any critical or high-severity vulnerabilities in the analyzed network infrastructure.</p>
                        <p><strong>Assessment Coverage:</strong> Gateway services, device configurations, DNS security, common protocol weaknesses</p>
                    </div>
                </div>
            """
        
        # Categorize vulnerabilities
        high_vulns = [v for v in vulns if v.get('severity') == 'High']
        medium_vulns = [v for v in vulns if v.get('severity') == 'Medium']
        low_vulns = [v for v in vulns if v.get('severity') == 'Low']
        
        vuln_cards = ""
        for vuln in vulns:
            severity_class = vuln.get("severity", "").lower()
            icon = "🚨" if severity_class == "high" else "⚠️" if severity_class == "medium" else "ℹ️"
            
            vuln_cards += f"""
                <div class="vulnerability-card {severity_class}">
                    <h4 style="margin-bottom: 15px; font-size: 1.2em;">
                        {icon} <span class="badge badge-{severity_class}">{vuln.get('severity', 'Unknown').upper()}</span>
                        {vuln.get('type', 'Unknown Vulnerability')}
                    </h4>
                    <p style="margin: 10px 0;"><strong>Affected Device:</strong> <code>{vuln.get('device', 'N/A')}</code></p>
                    <p style="margin: 10px 0;"><strong>Description:</strong> {vuln.get('description', 'No description available')}</p>
                    <p style="margin: 10px 0; padding: 10px; background: rgba(255,255,255,0.7); border-radius: 5px;">
                        <strong>🛡️ Recommendation:</strong> {vuln.get('recommendation', 'No recommendation available')}
                    </p>
                </div>
            """
        
        summary_text = f"""
        <div class="warning-box">
            <h3 style="margin-top: 0; color: #f57c00;">⚠️ Vulnerability Summary</h3>
            <p><strong>Total Vulnerabilities Found:</strong> {len(vulns)}</p>
            <ul style="margin: 10px 0; padding-left: 20px;">
                <li><strong>High Severity:</strong> {len(high_vulns)} {'🚨 Immediate action required' if high_vulns else ''}</li>
                <li><strong>Medium Severity:</strong> {len(medium_vulns)} {'⚠️ Should be addressed soon' if medium_vulns else ''}</li>
                <li><strong>Low Severity:</strong> {len(low_vulns)}</li>
            </ul>
            <p style="margin-top: 15px;"><strong>Risk Assessment:</strong> {'CRITICAL - Immediate remediation required' if len(high_vulns) > 0 else 'MODERATE - Address issues within 30 days' if len(medium_vulns) > 0 else 'LOW - Monitor and address during regular maintenance'}</p>
        </div>
        """
        
        return f"""
            <div class="section">
                <h2 class="section-title">🔒 Vulnerability Assessment</h2>
                {summary_text}
                <h3 class="subsection-title">Detailed Findings</h3>
                {vuln_cards}
            </div>
        """
    
    def _generate_recommendations_section(self):
        """Generate recommendations section"""
        if not self.data.post_auth_data:
            return ""
        
        recommendations = self.data.post_auth_data.get("recommendations", [])
        
        if not recommendations:
            return ""
        
        rec_items = ""
        priority_colors = {"Critical": "#c62828", "High": "#f57c00", "Medium": "#fbc02d", "Low": "#388e3c"}
        priority_icons = {"Critical": "🚨", "High": "⚠️", "Medium": "⚡", "Low": "ℹ️"}
        
        for i, rec in enumerate(recommendations, 1):
            priority = rec.get("priority", "Low")
            color = priority_colors.get(priority, "#757575")
            icon = priority_icons.get(priority, "•")
            
            rec_items += f"""
                <div class="vulnerability-card" style="border-color: {color};">
                    <h4 style="margin-bottom: 15px; color: {color}; font-size: 1.15em;">
                        {icon} <strong>[{priority.upper()}]</strong> {i}. {rec.get('title', 'Security Recommendation')}
                    </h4>
                    <p style="margin: 10px 0; line-height: 1.6;">{rec.get('description', 'No description provided')}</p>
                    {f'<p style="margin-top: 10px; padding: 10px; background: rgba(255,255,255,0.7); border-radius: 5px;"><strong>Implementation:</strong> {rec.get("implementation", "Contact network administrator")}</p>' if rec.get('implementation') else ''}
                </div>
            """
        
        return f"""
            <div class="section">
                <h2 class="section-title">💡 Security Recommendations</h2>
                <div class="info-box">
                    <h3 style="margin-top: 0; color: #1976d2;">Prioritized Action Plan</h3>
                    <p>Based on the security assessment, the following recommendations are provided in priority order. 
                    Critical and High priority items should be addressed immediately to maintain network security.</p>
                    <p><strong>Total Recommendations:</strong> {len(recommendations)}</p>
                </div>
                {rec_items}
            </div>
        """

# ============================================================
# PDF REPORT GENERATOR
# ============================================================
class PDFReportGenerator:
    """Generate PDF reports using ReportLab"""
    
    def __init__(self, data, charts):
        self.data = data
        self.charts = charts
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        self.styles.add(ParagraphStyle(
            name='SectionTitle',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#667eea'),
            spaceBefore=20,
            spaceAfter=12,
            fontName='Helvetica-Bold'
        ))
    
    def generate(self, output_file="wifi_security_report.pdf"):
        """Generate complete PDF report"""
        if not REPORTLAB_AVAILABLE:
            print(f"{Colors.RED}  ❌ ReportLab not installed. Cannot generate PDF.{Colors.ENDC}")
            return None
        
        print(f"{Colors.CYAN}📄 Generating PDF report...{Colors.ENDC}")
        
        try:
            doc = SimpleDocTemplate(output_file, pagesize=letter,
                                   rightMargin=72, leftMargin=72,
                                   topMargin=72, bottomMargin=18)
            
            story = []
            
            # Title Page
            story.extend(self._create_title_page())
            story.append(PageBreak())
            
            # Executive Summary
            story.extend(self._create_executive_summary())
            story.append(PageBreak())
            
            # Visualizations
            story.extend(self._create_visualizations())
            story.append(PageBreak())
            
            # Detailed Findings
            story.extend(self._create_detailed_findings())
            
            # Build PDF
            doc.build(story)
            
            print(f"{Colors.GREEN}  ✓ PDF report saved to {output_file}{Colors.ENDC}")
            return output_file
            
        except Exception as e:
            print(f"{Colors.RED}  ❌ Error generating PDF: {e}{Colors.ENDC}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_title_page(self):
        """Create title page"""
        elements = []
        
        # Title
        elements.append(Spacer(1, 2*inch))
        title = Paragraph("WiFi Security Analysis Report", self.styles['CustomTitle'])
        elements.append(title)
        elements.append(Spacer(1, 0.3*inch))
        
        # Subtitle
        subtitle = Paragraph("Comprehensive Network Security Assessment", self.styles['Heading3'])
        elements.append(subtitle)
        elements.append(Spacer(1, 1*inch))
        
        # Metadata
        meta_text = f"""
        <para alignment="center">
        <b>Generated:</b> {self.data.timestamp.strftime('%B %d, %Y at %H:%M:%S')}<br/>
        <b>Tool:</b> WiFi Security Analyzer v1.0<br/>
        <b>Team:</b> Group D
        </para>
        """
        elements.append(Paragraph(meta_text, self.styles['Normal']))
        
        return elements
    
    def _create_executive_summary(self):
        """Create executive summary section"""
        elements = []
        
        elements.append(Paragraph("Executive Summary", self.styles['SectionTitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        risk_dist = self.data.get_risk_distribution()
        total_networks = sum(risk_dist.values())
        
        summary_data = [
            ['Metric', 'Value'],
            ['Total Networks Detected', str(total_networks)],
            ['High-Risk Networks', str(risk_dist.get('High', 0))],
            ['Medium-Risk Networks', str(risk_dist.get('Medium', 0))],
            ['Low-Risk Networks', str(risk_dist.get('Low', 0))],
        ]
        
        table = Table(summary_data, colWidths=[4*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(table)
        
        return elements
    
    def _create_visualizations(self):
        """Create visualizations section"""
        elements = []
        
        elements.append(Paragraph("Security Analysis Visualizations", self.styles['SectionTitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Add charts
        for chart_name, chart_path in self.charts.items():
            if chart_path and os.path.exists(chart_path):
                try:
                    img = Image(chart_path, width=5*inch, height=3*inch)
                    elements.append(img)
                    elements.append(Spacer(1, 0.3*inch))
                except:
                    pass
        
        return elements
    
    def _create_detailed_findings(self):
        """Create detailed findings section"""
        elements = []
        
        elements.append(Paragraph("Detailed Findings", self.styles['SectionTitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Network table (simplified for PDF)
        if self.data.pre_auth_data:
            elements.append(Paragraph("Top Detected Networks", self.styles['Heading3']))
            elements.append(Spacer(1, 0.1*inch))
            
            # Limit to top 20 for PDF
            networks = sorted(
                self.data.pre_auth_data[:20],
                key=lambda x: ({"High": 0, "Medium": 1, "Low": 2, "Unknown": 3}.get(x.get("risk", "Unknown"), 3))
            )
            
            table_data = [['SSID', 'Security', 'Channel', 'Risk']]
            for net in networks:
                table_data.append([
                    net.get('ssid', 'N/A')[:20],
                    net.get('security', 'N/A'),
                    str(net.get('channel', '?')),
                    net.get('risk', 'Unknown')
                ])
            
            table = Table(table_data, colWidths=[2.5*inch, 1.5*inch, 0.8*inch, 1*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
            ]))
            
            elements.append(table)
        
        return elements

# ============================================================
# MAIN REPORT GENERATOR
# ============================================================
class WifiReportGenerator:
    """Main report generator orchestrator"""
    
    def __init__(self, pre_auth_file=None, post_auth_file=None, output_dir="reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Load data
        self.data = ReportData(
            scan_file=pre_auth_file or "wifi_scan.ndjson",
            post_auth_file=post_auth_file or "post_auth_scan.json"
        )
        
        # Generate charts
        chart_gen = ChartGenerator(output_dir=str(self.output_dir))
        self.charts = {
            'risk': chart_gen.generate_risk_pie_chart(self.data.get_risk_distribution()),
            'channel': chart_gen.generate_channel_bar_chart(self.data.get_channel_distribution()),
            'security': chart_gen.generate_security_bar_chart(self.data.get_security_types()),
            'signal': chart_gen.generate_signal_strength_chart(self.data),
            'timeline': chart_gen.generate_timeline_chart(self.data)
        }
    
    def generate_all(self):
        """Generate all report formats"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}📊 WiFi Security Report Generator{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.ENDC}\n")
        
        generated_files = []
        
        # Generate HTML
        html_gen = HTMLReportGenerator(self.data, self.charts)
        html_file = html_gen.generate(str(self.output_dir / "wifi_security_report.html"))
        if html_file:
            generated_files.append(html_file)
        
        # Generate PDF
        if REPORTLAB_AVAILABLE:
            pdf_gen = PDFReportGenerator(self.data, self.charts)
            pdf_file = pdf_gen.generate(str(self.output_dir / "wifi_security_report.pdf"))
            if pdf_file:
                generated_files.append(pdf_file)
        
        # Generate summary file
        summary_file = self._generate_summary_file()
        if summary_file:
            generated_files.append(summary_file)
        
        # Print summary
        print(f"\n{Colors.BOLD}{Colors.GREEN}{'='*60}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.GREEN}✓ Report Generation Complete!{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.GREEN}{'='*60}{Colors.ENDC}\n")
        
        if generated_files:
            print(f"{Colors.BOLD}Generated Reports:{Colors.ENDC}")
            for f in generated_files:
                print(f"  {Colors.CYAN}→ {f}{Colors.ENDC}")
        
        print(f"\n{Colors.DIM}View reports in the '{self.output_dir}' directory{Colors.ENDC}\n")
        
        return generated_files
    
    def _generate_summary_file(self):
        """Generate a text summary file with key metrics"""
        try:
            summary_path = self.output_dir / "REPORT_SUMMARY.txt"
            risk_dist = self.data.get_risk_distribution()
            stats = self.data.get_statistics()
            total = sum(risk_dist.values())
            
            with open(summary_path, 'w') as f:
                f.write("=" * 70 + "\n")
                f.write("WiFi Security Analysis - Report Summary\n")
                f.write("=" * 70 + "\n\n")
                f.write(f"Report Generated: {self.data.timestamp.strftime('%B %d, %Y at %H:%M:%S')}\n")
                f.write(f"Tool Version: WiFi Security Analyzer v2.0 Enhanced\n")
                f.write(f"Report ID: {self.data.timestamp.strftime('%Y%m%d_%H%M%S')}\n")
                f.write("\n" + "-" * 70 + "\n")
                f.write("EXECUTIVE SUMMARY\n")
                f.write("-" * 70 + "\n\n")
                f.write(f"Total Networks Discovered: {total}\n")
                f.write(f"High-Risk Networks: {risk_dist.get('High', 0)} ({risk_dist.get('High', 0)/max(total,1)*100:.1f}%)\n")
                f.write(f"Medium-Risk Networks: {risk_dist.get('Medium', 0)} ({risk_dist.get('Medium', 0)/max(total,1)*100:.1f}%)\n")
                f.write(f"Low-Risk Networks: {risk_dist.get('Low', 0)} ({risk_dist.get('Low', 0)/max(total,1)*100:.1f}%)\n")
                f.write(f"\nAverage Signal Strength: {stats.get('avg_signal', 0):.1f} dBm\n")
                f.write(f"Unique Channels in Use: {stats.get('unique_channels', 0)}\n")
                f.write(f"Most Congested Channel: {stats.get('most_congested_channel', 'N/A')}\n")
                f.write(f"Hidden Networks: {stats.get('hidden_networks', 0)}\n")
                
                # Security assessment
                security_data = self.data.get_security_types()
                secure = sum(security_data.get(proto, 0) for proto in ["WPA2/RSN", "WPA3"])
                insecure = sum(security_data.get(proto, 0) for proto in ["Open", "WEP", "WEP/Unknown-Encrypted"])
                f.write(f"\nSecurity Score: {secure}/{total} ({secure/max(total,1)*100:.0f}/100)\n")
                f.write(f"Secure Networks (WPA2/WPA3): {secure}\n")
                f.write(f"Insecure Networks (Open/WEP): {insecure}\n")
                
                if self.data.post_auth_data:
                    f.write("\n" + "-" * 70 + "\n")
                    f.write("POST-AUTHENTICATION ANALYSIS\n")
                    f.write("-" * 70 + "\n\n")
                    f.write(f"Target Network: {self.data.post_auth_data.get('ssid', 'N/A')}\n")
                    devices = self.data.post_auth_data.get('devices', [])
                    f.write(f"Connected Devices: {len(devices)}\n")
                    vulns = self.data.post_auth_data.get('vulnerabilities', [])
                    high_vulns = sum(1 for v in vulns if v.get('severity') == 'High')
                    med_vulns = sum(1 for v in vulns if v.get('severity') == 'Medium')
                    f.write(f"Vulnerabilities Found: {len(vulns)} (High: {high_vulns}, Medium: {med_vulns})\n")
                
                f.write("\n" + "-" * 70 + "\n")
                f.write("GENERATED REPORTS\n")
                f.write("-" * 70 + "\n\n")
                f.write("• wifi_security_report.html - Comprehensive HTML report\n")
                f.write("• risk_distribution.png - Risk analysis pie chart\n")
                f.write("• security_types.png - Security protocol distribution\n")
                f.write("• channel_distribution.png - Channel congestion analysis\n")
                f.write("• signal_strength.png - Signal quality visualization\n")
                f.write("• scan_timeline.png - Network discovery timeline\n")
                
                f.write("\n" + "=" * 70 + "\n")
                f.write("End of Summary\n")
                f.write("=" * 70 + "\n")
            
            print(f"{Colors.GREEN}  ✓ Summary file saved to {summary_path}{Colors.ENDC}")
            return str(summary_path)
        except Exception as e:
            print(f"{Colors.YELLOW}  ⚠ Could not generate summary file: {e}{Colors.ENDC}")
            return None

# ============================================================
# COMMAND LINE INTERFACE
# ============================================================
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="WiFi Security Report Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 wifi_report_generator.py
  python3 wifi_report_generator.py --pre-auth wifi_scan.ndjson --post-auth post_auth_scan.json
  python3 wifi_report_generator.py --output-dir my_reports
        """
    )
    
    parser.add_argument("--pre-auth", default="wifi_scan.ndjson", 
                       help="Pre-authentication scan data (NDJSON)")
    parser.add_argument("--post-auth", default="post_auth_scan.json",
                       help="Post-authentication scan data (JSON)")
    parser.add_argument("--output-dir", default="reports",
                       help="Output directory for reports")
    
    args = parser.parse_args()
    
    try:
        generator = WifiReportGenerator(
            pre_auth_file=args.pre_auth,
            post_auth_file=args.post_auth,
            output_dir=args.output_dir
        )
        generator.generate_all()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}⏸  Report generation interrupted{Colors.ENDC}")
    except Exception as e:
        print(f"\n{Colors.RED}❌ Error: {e}{Colors.ENDC}")
        import traceback
        traceback.print_exc()
