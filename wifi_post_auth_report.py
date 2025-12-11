#!/usr/bin/env python3
# ============================================================
# WiFi Security Analyzer - Post-Authentication Report Generator
# Author: Group D - WiFi Security Analyzer Team
# Generates HTML report for authenticated network scan
# ============================================================

import json
import os
import sys
import base64
from datetime import datetime
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# Configure matplotlib
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'Helvetica', 'DejaVu Sans']
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 14

# ============================================================
# COLORS
# ============================================================
class Colors:
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

# ============================================================
# POST-AUTH DATA LOADER
# ============================================================
class PostAuthData:
    """Load and manage post-authentication scan data"""
    
    def __init__(self, ndjson_file, summary_file=None):
        self.devices = []
        self.network_info = {}
        self.gateway_info = {}
        self.vulnerabilities = []
        self.http_traffic = []
        self.timestamp = datetime.now()
        self.ssid = "Unknown"
        
        # Load NDJSON data (devices)
        if os.path.exists(ndjson_file):
            self.load_ndjson_data(ndjson_file)
        
        # Load summary JSON if available (for detailed info)
        if summary_file and os.path.exists(summary_file):
            self.load_summary_data(summary_file)
    
    def load_ndjson_data(self, filepath):
        """Load NDJSON post-auth data"""
        print(f"{Colors.CYAN}📂 Loading post-auth data from {filepath}...{Colors.ENDC}")
        
        try:
            with open(filepath, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        if entry.get("device_type") == "gateway":
                            self.gateway_info = entry
                        else:
                            self.devices.append(entry)
                        
                        # Extract network metadata from first entry
                        if not self.ssid or self.ssid == "Unknown":
                            self.ssid = entry.get("ssid", "Unknown")
                            self.network_info = {
                                "network": entry.get("network"),
                                "gateway": entry.get("gateway"),
                                "timestamp": entry.get("timestamp")
                            }
                    except json.JSONDecodeError:
                        continue
            
            print(f"{Colors.GREEN}  ✓ Loaded {len(self.devices)} devices{Colors.ENDC}")
            
        except Exception as e:
            print(f"{Colors.RED}  ❌ Error loading post-auth data: {e}{Colors.ENDC}")
    
    def load_summary_data(self, filepath):
        """Load summary JSON for additional details"""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
                self.vulnerabilities = data.get("vulnerabilities", [])
                self.http_traffic = data.get("http_traffic", [])
                if data.get("network_info"):
                    self.network_info.update(data["network_info"])
                if data.get("gateway_info") and not self.gateway_info:
                    self.gateway_info = data["gateway_info"]
        except Exception as e:
            print(f"{Colors.YELLOW}  ⚠ Could not load summary data: {e}{Colors.ENDC}")

# ============================================================
# CHART GENERATOR
# ============================================================
class PostAuthChartGenerator:
    """Generate charts for post-auth data"""
    
    def __init__(self, data, output_dir):
        self.data = data
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_device_risk_chart(self, filename="device_risk_distribution.png"):
        """Generate risk distribution pie chart"""
        risk_counts = {"High": 0, "Medium": 0, "Low": 0, "Unknown": 0}
        
        for device in self.data.devices:
            risk = device.get("risk", "Unknown")
            risk_counts[risk] = risk_counts.get(risk, 0) + 1
        
        # Add gateway risk
        if self.data.gateway_info:
            risk = self.data.gateway_info.get("risk", "Medium")
            risk_counts[risk] = risk_counts.get(risk, 0) + 1
        
        # Filter out zero counts
        labels = []
        sizes = []
        colors_list = []
        
        color_map = {
            "High": "#e74c3c",
            "Medium": "#f39c12",
            "Low": "#27ae60",
            "Unknown": "#95a5a6"
        }
        
        for risk, count in risk_counts.items():
            if count > 0:
                labels.append(f"{risk} ({count})")
                sizes.append(count)
                colors_list.append(color_map[risk])
        
        if not sizes:
            return None
        
        fig, ax = plt.subplots(figsize=(10, 7), dpi=300)
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            colors=colors_list,
            autopct='%1.1f%%',
            startangle=90,
            textprops={'fontsize': 11, 'weight': 'bold'},
            pctdistance=0.85
        )
        
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontsize(12)
            autotext.set_weight('bold')
        
        ax.set_title('Device Risk Distribution', fontsize=16, weight='bold', pad=20)
        
        plt.tight_layout()
        output_path = self.output_dir / filename
        plt.savefig(output_path, bbox_inches='tight', dpi=300)
        plt.close()
        
        return str(output_path)
    
    def generate_open_ports_chart(self, filename="open_ports_distribution.png"):
        """Generate chart showing devices with open ports"""
        devices_with_ports = []
        port_counts = []
        
        for device in self.data.devices:
            open_ports = device.get("open_ports", [])
            if open_ports:
                ip = device.get("ip", "Unknown")
                hostname = device.get("hostname", "Unknown")
                label = hostname if hostname != "Unknown" else ip
                devices_with_ports.append(label[:20])  # Truncate long names
                port_counts.append(len(open_ports))
        
        # Add gateway if it has ports
        if self.data.gateway_info and self.data.gateway_info.get("open_ports"):
            devices_with_ports.append("Gateway")
            port_counts.append(len(self.data.gateway_info["open_ports"]))
        
        if not devices_with_ports:
            return None
        
        # Limit to top 15 devices
        if len(devices_with_ports) > 15:
            sorted_pairs = sorted(zip(port_counts, devices_with_ports), reverse=True)[:15]
            port_counts, devices_with_ports = zip(*sorted_pairs)
            port_counts = list(port_counts)
            devices_with_ports = list(devices_with_ports)
        
        fig, ax = plt.subplots(figsize=(12, max(6, len(devices_with_ports) * 0.4)), dpi=300)
        
        colors = ['#e74c3c' if c > 10 else '#f39c12' if c > 5 else '#3498db' 
                  for c in port_counts]
        
        bars = ax.barh(devices_with_ports, port_counts, color=colors, edgecolor='black', linewidth=0.5)
        
        ax.set_xlabel('Number of Open Ports', fontsize=12, weight='bold')
        ax.set_title('Devices with Open Ports', fontsize=16, weight='bold', pad=20)
        ax.grid(axis='x', alpha=0.3, linestyle='--')
        
        # Add value labels on bars
        for i, (bar, count) in enumerate(zip(bars, port_counts)):
            ax.text(count + 0.1, i, str(count), va='center', fontsize=10, weight='bold')
        
        plt.tight_layout()
        output_path = self.output_dir / filename
        plt.savefig(output_path, bbox_inches='tight', dpi=300)
        plt.close()
        
        return str(output_path)
    
    def generate_vulnerability_chart(self, filename="vulnerabilities_severity.png"):
        """Generate vulnerability severity distribution"""
        if not self.data.vulnerabilities:
            return None
        
        severity_counts = {"High": 0, "Medium": 0, "Low": 0}
        
        for vuln in self.data.vulnerabilities:
            severity = vuln.get("severity", "Low")
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        labels = []
        sizes = []
        colors_list = []
        
        color_map = {"High": "#e74c3c", "Medium": "#f39c12", "Low": "#3498db"}
        
        for severity in ["High", "Medium", "Low"]:
            count = severity_counts.get(severity, 0)
            if count > 0:
                labels.append(f"{severity} ({count})")
                sizes.append(count)
                colors_list.append(color_map[severity])
        
        if not sizes:
            return None
        
        fig, ax = plt.subplots(figsize=(10, 7), dpi=300)
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            colors=colors_list,
            autopct='%1.1f%%',
            startangle=90,
            textprops={'fontsize': 11, 'weight': 'bold'}
        )
        
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontsize(12)
            autotext.set_weight('bold')
        
        ax.set_title('Vulnerability Severity Distribution', fontsize=16, weight='bold', pad=20)
        
        plt.tight_layout()
        output_path = self.output_dir / filename
        plt.savefig(output_path, bbox_inches='tight', dpi=300)
        plt.close()
        
        return str(output_path)

# ============================================================
# HTML REPORT GENERATOR
# ============================================================
class PostAuthHTMLGenerator:
    """Generate HTML report for post-auth scan"""
    
    def __init__(self, data, chart_generator, output_dir):
        self.data = data
        self.chart_gen = chart_generator
        self.output_dir = Path(output_dir)
        self.charts = {}
    
    def generate(self, output_file="post_auth_report.html"):
        """Generate complete HTML report"""
        print(f"\n{Colors.CYAN}📊 Generating post-authentication HTML report...{Colors.ENDC}")
        
        # Generate charts
        print(f"{Colors.CYAN}📈 Creating visualizations...{Colors.ENDC}")
        self.charts['risk'] = self.chart_gen.generate_device_risk_chart()
        self.charts['ports'] = self.chart_gen.generate_open_ports_chart()
        self.charts['vulns'] = self.chart_gen.generate_vulnerability_chart()
        
        # Generate HTML
        html_content = self._generate_html()
        
        # Save report
        output_path = self.output_dir / output_file
        with open(output_path, 'w') as f:
            f.write(html_content)
        
        abs_path = output_path.resolve()
        print(f"{Colors.GREEN}✓ HTML report saved to {abs_path}{Colors.ENDC}")
        print(f"{Colors.CYAN}🔗 file://{abs_path}{Colors.ENDC}")
        
        return str(abs_path)
    
    def _img_to_base64(self, img_path):
        """Convert image to base64"""
        if not img_path or not os.path.exists(img_path):
            return ""
        with open(img_path, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8')
    
    def _generate_html(self):
        """Generate complete HTML content"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Post-Authentication Network Report - {self.data.ssid}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        
        .header .subtitle {{
            font-size: 1.2em;
            opacity: 0.9;
            margin-top: 10px;
        }}
        
        .content {{
            padding: 40px;
        }}
        
        .section {{
            margin-bottom: 40px;
        }}
        
        .section-title {{
            font-size: 1.8em;
            color: #2c3e50;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 3px solid #3498db;
        }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .stat-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        
        .stat-card h3 {{
            font-size: 2.5em;
            margin-bottom: 5px;
        }}
        
        .stat-card p {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        
        .chart-container {{
            margin: 30px 0;
            text-align: center;
        }}
        
        .chart-container img {{
            max-width: 100%;
            height: auto;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        
        thead {{
            background: linear-gradient(135deg, #3498db 0%, #2980b9 100%);
            color: white;
        }}
        
        th, td {{
            padding: 15px;
            text-align: left;
        }}
        
        th {{
            font-weight: 600;
            text-transform: uppercase;
            font-size: 0.9em;
            letter-spacing: 0.5px;
        }}
        
        tbody tr {{
            border-bottom: 1px solid #ecf0f1;
        }}
        
        tbody tr:hover {{
            background-color: #f8f9fa;
        }}
        
        tbody tr:nth-child(even) {{
            background-color: #f8f9fa;
        }}
        
        .risk-high {{
            color: #e74c3c;
            font-weight: bold;
        }}
        
        .risk-medium {{
            color: #f39c12;
            font-weight: bold;
        }}
        
        .risk-low {{
            color: #27ae60;
            font-weight: bold;
        }}
        
        .badge {{
            display: inline-block;
            padding: 5px 12px;
            border-radius: 12px;
            font-size: 0.85em;
            font-weight: 600;
        }}
        
        .badge-high {{
            background-color: #e74c3c;
            color: white;
        }}
        
        .badge-medium {{
            background-color: #f39c12;
            color: white;
        }}
        
        .badge-low {{
            background-color: #27ae60;
            color: white;
        }}
        
        .vulnerability-item {{
            background: #fff3cd;
            border-left: 4px solid #f39c12;
            padding: 15px;
            margin: 15px 0;
            border-radius: 5px;
        }}
        
        .vulnerability-item.high {{
            background: #f8d7da;
            border-left-color: #e74c3c;
        }}
        
        .stat-card.warning {{
            background: #fff3cd;
            border-left: 4px solid #f39c12;
        }}
        
        .stat-card.warning h3 {{
            color: #f39c12;
        }}
        
        .footer {{
            background: #2c3e50;
            color: white;
            padding: 20px;
            text-align: center;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🛡️ Post-Authentication Network Report</h1>
            <div class="subtitle">Network: {self.data.ssid}</div>
            <div class="subtitle">Scan Date: {timestamp}</div>
        </div>
        
        <div class="content">
            {self._generate_summary_section()}
            {self._generate_network_info_section()}
            {self._generate_devices_section()}
            {self._generate_http_traffic_section()}
            {self._generate_vulnerabilities_section()}
        </div>
        
        <div class="footer">
            <p>Generated by WiFi Security Analyzer - Group D</p>
            <p>Educational Network Security Assessment Tool</p>
            <p style="margin-top: 10px; opacity: 0.7;">Report generated on {timestamp}</p>
        </div>
    </div>
</body>
</html>"""
        
        return html
    
    def _generate_summary_section(self):
        """Generate summary statistics"""
        total_devices = len(self.data.devices)
        if self.data.gateway_info:
            total_devices += 1
        
        devices_with_ports = sum(1 for d in self.data.devices if d.get("open_ports"))
        if self.data.gateway_info and self.data.gateway_info.get("open_ports"):
            devices_with_ports += 1
        
        high_risk = sum(1 for d in self.data.devices if d.get("risk") == "High")
        if self.data.gateway_info and self.data.gateway_info.get("risk") == "High":
            high_risk += 1
        
        vuln_count = len(self.data.vulnerabilities)
        http_count = len(self.data.http_traffic)
        
        html = f"""
        <div class="section">
            <h2 class="section-title">📊 Summary Statistics</h2>
            <div class="stats-grid">
                <div class="stat-card">
                    <h3>{total_devices}</h3>
                    <p>Total Devices</p>
                </div>
                <div class="stat-card">
                    <h3>{devices_with_ports}</h3>
                    <p>Devices with Open Ports</p>
                </div>
                <div class="stat-card">
                    <h3>{high_risk}</h3>
                    <p>High Risk Devices</p>
                </div>
                <div class="stat-card {'warning' if http_count > 0 else ''}">
                    <h3>{http_count}</h3>
                    <p>HTTP Requests Detected</p>
                </div>
                <div class="stat-card {'warning' if vuln_count > 0 else ''}">
                    <h3>{vuln_count}</h3>
                    <p>Vulnerabilities Found</p>
                </div>
            </div>
        """
        
        # Add risk chart if available
        if self.charts.get('risk'):
            risk_b64 = self._img_to_base64(self.charts['risk'])
            if risk_b64:
                html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{risk_b64}" alt="Device Risk Distribution">
            </div>
        """
        
        html += "</div>"
        return html
    
    def _generate_network_info_section(self):
        """Generate network information section"""
        network = self.data.network_info.get("network", "Unknown")
        gateway = self.data.network_info.get("gateway", "Unknown")
        
        html = f"""
        <div class="section">
            <h2 class="section-title">🌐 Network Information</h2>
            <table>
                <thead>
                    <tr>
                        <th>Property</th>
                        <th>Value</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><strong>SSID</strong></td>
                        <td>{self.data.ssid}</td>
                    </tr>
                    <tr>
                        <td><strong>Network Range</strong></td>
                        <td>{network}</td>
                    </tr>
                    <tr>
                        <td><strong>Gateway</strong></td>
                        <td>{gateway}</td>
                    </tr>
                </tbody>
            </table>
        </div>
        """
        return html
    
    def _generate_devices_section(self):
        """Generate devices table and charts"""
        html = f"""
        <div class="section">
            <h2 class="section-title">💻 Connected Devices</h2>
        """
        
        # Add open ports chart if available
        if self.charts.get('ports'):
            ports_b64 = self._img_to_base64(self.charts['ports'])
            if ports_b64:
                html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{ports_b64}" alt="Open Ports Distribution">
            </div>
        """
        
        # Devices table
        html += """
            <table class="devices-table">
                <thead>
                    <tr>
                        <th>IP Address</th>
                        <th>MAC Address</th>
                        <th>Hostname</th>
                        <th>Vendor/Manufacturer</th>
                        <th>Device Type</th>
                        <th>OS</th>
                        <th>Open Ports</th>
                        <th>Risk</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        # Add gateway first if present (gateway should not appear in regular devices list)
        gateway_ip = self.data.network_info.get('gateway') or self.data.gateway_info.get('ip') if self.data.gateway_info else None
        
        if self.data.gateway_info:
            g = self.data.gateway_info
            ports = g.get("open_ports", [])
            ports_list = []
            for p in ports[:5]:
                port_str = f"{p.get('port', '?')}/{p.get('service', '?')}"
                if p.get('version'):
                    version = p['version'][:20] + "..." if len(p.get('version', '')) > 20 else p['version']
                    port_str += f" ({version})"
                ports_list.append(port_str)
            
            ports_str = ", ".join(ports_list)
            if len(ports) > 5:
                ports_str += f" +{len(ports) - 5} more"
            
            risk = g.get("risk", "Medium")
            device_type = g.get('device_type', 'Gateway/Router')
            os_type = g.get('os', 'Network Device')
            vendor = g.get('vendor', 'Unknown')
            
            # Get MAC from gateway info or try to find it
            gateway_mac = g.get('mac', 'Unknown')
            if gateway_mac == 'Unknown':
                # Try to get from network_info
                gateway_mac = self.data.network_info.get('gateway_mac', 'Unknown')
            
            html += f"""
                    <tr>
                        <td><strong>{g.get('ip', 'Unknown')}</strong></td>
                        <td style="font-family: monospace; font-size: 0.9em;">{gateway_mac}</td>
                        <td><strong>Gateway/Router</strong></td>
                        <td>{vendor}</td>
                        <td><span class="badge badge-medium">{device_type}</span></td>
                        <td>{os_type}</td>
                        <td style="font-size: 0.85em;">{ports_str if ports_str else 'None'}</td>
                        <td><span class="badge badge-{risk.lower()}">{risk}</span></td>
                    </tr>
            """
        
        # Add other devices (excluding gateway if it appears in devices list)
        for device in self.data.devices:
            # Skip if this is the gateway (already shown above)
            if gateway_ip and device.get('ip') == gateway_ip:
                continue
            # Build detailed ports string with versions
            ports = device.get("open_ports", [])
            ports_list = []
            for p in ports[:5]:
                port_str = f"{p.get('port', '?')}/{p.get('service', '?')}"
                if p.get('version'):
                    version = p['version'][:20] + "..." if len(p.get('version', '')) > 20 else p['version']
                    port_str += f" ({version})"
                ports_list.append(port_str)
            
            ports_str = ", ".join(ports_list)
            if len(ports) > 5:
                ports_str += f" +{len(ports) - 5} more"
            
            risk = device.get("risk", "Low")
            device_type = device.get('device_type', 'Unknown')
            os_type = device.get('os', 'Unknown')
            vendor = device.get('vendor', 'Unknown Vendor')
            
            html += f"""
                    <tr>
                        <td>{device.get('ip', 'Unknown')}</td>
                        <td style="font-family: monospace; font-size: 0.9em;">{device.get('mac', 'Unknown')}</td>
                        <td>{device.get('hostname', 'Unknown')}</td>
                        <td>{vendor}</td>
                        <td><span class="badge badge-medium">{device_type}</span></td>
                        <td>{os_type}</td>
                        <td style="font-size: 0.85em;">{ports_str if ports_str else 'None'}</td>
                        <td><span class="badge badge-{risk.lower()}">{risk}</span></td>
                    </tr>
            """
        
        html += """
                </tbody>
            </table>
        </div>
        """
        return html
    
    def _generate_http_traffic_section(self):
        """Generate HTTP traffic analysis section"""
        if not self.data.http_traffic:
            return """
        <div class="section">
            <h2 class="section-title">🔒 HTTP Traffic Analysis</h2>
            <p style="color: #27ae60; font-size: 1.2em; font-weight: bold;">
                ✓ No unencrypted HTTP traffic detected during monitoring period.
            </p>
            <p style="color: #7f8c8d; margin-top: 10px;">
                This is good! All web traffic appears to be encrypted (HTTPS).
            </p>
        </div>
            """
        
        html = f"""
        <div class="section">
            <h2 class="section-title">🚨 HTTP Traffic Analysis</h2>
            <div style="background: #f8d7da; border-left: 4px solid #e74c3c; padding: 15px; margin-bottom: 20px; border-radius: 5px;">
                <strong style="color: #e74c3c;">⚠️ Warning:</strong> Detected {len(self.data.http_traffic)} unencrypted HTTP requests!
                <br>
                <span style="color: #721c24;">Data transmitted over HTTP can be intercepted and read by attackers.</span>
            </div>
            
            <table class="devices-table">
                <thead>
                    <tr>
                        <th>Time</th>
                        <th>Source IP</th>
                        <th>Destination</th>
                        <th>Method</th>
                        <th>URL</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        for traffic in self.data.http_traffic[:50]:  # Limit to 50 entries
            timestamp = traffic.get('timestamp', 'Unknown')
            src_ip = traffic.get('src_ip', 'Unknown')
            host = traffic.get('host', 'Unknown')
            method = traffic.get('method', 'GET')
            url = traffic.get('url', '/')
            
            # Truncate long URLs
            if len(url) > 50:
                url = url[:47] + "..."
            
            html += f"""
                    <tr>
                        <td>{timestamp}</td>
                        <td>{src_ip}</td>
                        <td>{host}</td>
                        <td><span class="badge badge-high">{method}</span></td>
                        <td style="font-family: monospace; font-size: 0.9em;">{url}</td>
                    </tr>
            """
        
        if len(self.data.http_traffic) > 50:
            html += f"""
                    <tr>
                        <td colspan="5" style="text-align: center; color: #7f8c8d; font-style: italic;">
                            ... and {len(self.data.http_traffic) - 50} more requests
                        </td>
                    </tr>
            """
        
        html += """
                </tbody>
            </table>
            
            <div style="background: #fff3cd; border-left: 4px solid #f39c12; padding: 15px; margin-top: 20px; border-radius: 5px;">
                <strong>💡 Recommendation:</strong> Enable HTTPS for all web services. Consider implementing SSL/TLS certificates.
            </div>
        </div>
        """
        return html
    
    def _generate_vulnerabilities_section(self):
        """Generate vulnerabilities section"""
        if not self.data.vulnerabilities:
            return """
        <div class="section">
            <h2 class="section-title">✅ Vulnerabilities</h2>
            <p style="color: #27ae60; font-size: 1.2em; font-weight: bold;">
                No critical vulnerabilities detected during this scan.
            </p>
        </div>
            """
        
        html = f"""
        <div class="section">
            <h2 class="section-title">⚠️ Vulnerabilities Detected</h2>
        """
        
        # Add vulnerability chart if available
        if self.charts.get('vulns'):
            vulns_b64 = self._img_to_base64(self.charts['vulns'])
            if vulns_b64:
                html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{vulns_b64}" alt="Vulnerability Severity">
            </div>
        """
        
        # Sort by severity
        severity_order = {"High": 0, "Medium": 1, "Low": 2}
        sorted_vulns = sorted(self.data.vulnerabilities, 
                             key=lambda v: severity_order.get(v.get("severity", "Low"), 3))
        
        for vuln in sorted_vulns:
            severity = vuln.get("severity", "Low")
            vuln_type = vuln.get("type", "Unknown")
            device = vuln.get("device", "Unknown")
            description = vuln.get("description", "No description")
            recommendation = vuln.get("recommendation", "No recommendation")
            
            html += f"""
            <div class="vulnerability-item {severity.lower()}">
                <h3><span class="badge badge-{severity.lower()}">{severity}</span> {vuln_type}</h3>
                <p><strong>Affected Device:</strong> {device}</p>
                <p><strong>Description:</strong> {description}</p>
                <p><strong>Recommendation:</strong> {recommendation}</p>
            </div>
            """
        
        html += "</div>"
        return html

# ============================================================
# MAIN GENERATOR
# ============================================================
class PostAuthReportGenerator:
    """Main report generator coordinator"""
    
    def __init__(self, ndjson_file, summary_file=None, output_dir="post_auth_reports"):
        self.data = PostAuthData(ndjson_file, summary_file)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.chart_gen = PostAuthChartGenerator(self.data, self.output_dir)
        self.html_gen = PostAuthHTMLGenerator(self.data, self.chart_gen, self.output_dir)
    
    def generate_report(self):
        """Generate complete post-auth report"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}Post-Authentication Report Generation{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}\n")
        
        report_path = self.html_gen.generate()
        
        print(f"\n{Colors.GREEN}{'='*70}{Colors.ENDC}")
        print(f"{Colors.GREEN}{Colors.BOLD}✓ Post-Auth Report Generation Complete!{Colors.ENDC}")
        print(f"{Colors.GREEN}{'='*70}{Colors.ENDC}\n")
        
        return report_path

# ============================================================
# COMMAND LINE INTERFACE
# ============================================================
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="WiFi Post-Authentication Report Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("--ndjson", required=True, help="Post-auth NDJSON data file")
    parser.add_argument("--summary", help="Post-auth summary JSON file (optional)")
    parser.add_argument("--output-dir", default="post_auth_reports", help="Output directory")
    
    args = parser.parse_args()
    
    try:
        generator = PostAuthReportGenerator(
            ndjson_file=args.ndjson,
            summary_file=args.summary,
            output_dir=args.output_dir
        )
        generator.generate_report()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}⏸  Report generation interrupted{Colors.ENDC}")
    except Exception as e:
        print(f"\n{Colors.RED}❌ Error: {e}{Colors.ENDC}")
        import traceback
        traceback.print_exc()
