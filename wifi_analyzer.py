#!/usr/bin/env python3
# ============================================================
# WiFi Security Analyzer - Main Orchestrator
# Author: Group D - WiFi Security Analyzer Team
# Complete WiFi security assessment workflow
# ============================================================
# ⚠️ LEGAL DISCLAIMER ⚠️
# This tool is designed for EDUCATIONAL PURPOSES ONLY.
# Only use this tool on networks you own or have explicit
# written permission to test. Unauthorized network scanning
# and penetration testing is illegal and unethical.
# The authors assume NO responsibility for misuse.
# ============================================================

import os
import sys
import argparse
import subprocess
import time
import json
import shutil
import getpass
from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple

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
# BANNER
# ============================================================
def print_banner():
    """Display main banner"""
    banner = f"""
{Colors.BOLD}{Colors.CYAN}╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║        🛡️  WiFi Security Analyzer - Complete Suite  🛡️         ║
║                                                                  ║
║              {Colors.YELLOW}Educational Network Security Tool{Colors.ENDC}{Colors.CYAN}                 ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝{Colors.ENDC}

{Colors.BOLD}Group D Members:{Colors.ENDC}
  • Ali Aboelela (221004293)
  • Amer Ashoush (221006722)
  • Karim Elmasry (221005999)
  • Omar Hamdy (221006553)

{Colors.BOLD}Instructors:{Colors.ENDC}
  • Dr. Mahmoud Alnaqa
  • Dr. Hesham El-Badawy

{Colors.DIM}{'='*70}{Colors.ENDC}
"""
    print(banner)

def print_legal_warning():
    """Display legal warning"""
    warning = f"""
{Colors.RED}{Colors.BOLD}⚠️  IMPORTANT LEGAL NOTICE ⚠️{Colors.ENDC}

This tool is for {Colors.CYAN}EDUCATIONAL PURPOSES{Colors.ENDC} only.
Only scan networks you {Colors.GREEN}OWN{Colors.ENDC} or have {Colors.GREEN}WRITTEN PERMISSION{Colors.ENDC} to test.
Unauthorized network scanning may be {Colors.RED}ILLEGAL{Colors.ENDC} in your jurisdiction.

{Colors.DIM}{'='*70}{Colors.ENDC}
"""
    print(warning)

# ============================================================
# WORKFLOW MANAGER
# ============================================================
class WorkflowManager:
    """Manage the complete WiFi security assessment workflow"""
    
    def __init__(self, args):
        self.args = args
        self.project_dir = Path(__file__).parent
        self.scan_timestamp = datetime.now()
        self.timestamp_str = self.scan_timestamp.strftime("%Y%m%d_%H%M%S")
        self.results_dir = self.project_dir / "results" / f"scan_{self.timestamp_str}"
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.report_timestamp = self.scan_timestamp.strftime("%Y-%m-%d %H:%M:%S")
        
        # File paths with timestamps to prevent overwrites
        self.scan_file = self.results_dir / f"wifi_scan_{self.timestamp_str}.ndjson"
        self.post_auth_file = self.results_dir / f"post_auth_scan_{self.timestamp_str}.ndjson"
        self.post_auth_summary = self.results_dir / f"post_auth_scan_{self.timestamp_str}_summary.json"
        self.report_dir = self.results_dir / "reports"
        self.post_auth_report_dir = self.results_dir / "post_auth_reports"
        self.pcap_file = self.results_dir / f"capture_{self.timestamp_str}.pcap" if args.pcap else None
        
        # Workflow state tracking
        self.scan_stats = {
            "start_time": datetime.now(),
            "pre_auth_complete": False,
            "post_auth_complete": False,
            "reports_generated": False,
            "networks_found": 0,
            "devices_found": 0,
            "vulnerabilities": 0
        }
        
    def check_root(self):
        """Check for root privileges"""
        if os.geteuid() != 0:
            print(f"{Colors.RED}{Colors.BOLD}❌ Error: This tool requires root privileges!{Colors.ENDC}")
            print(f"{Colors.YELLOW}💡 Run with: sudo python3 {sys.argv[0]} {' '.join(sys.argv[1:])}{Colors.ENDC}\n")
            return False
        return True
    
    def check_interface(self):
        """Check if wireless interface exists"""
        try:
            result = subprocess.run(["ip", "link", "show", self.args.interface],
                                   capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                print(f"{Colors.RED}❌ Interface {self.args.interface} not found{Colors.ENDC}")
                return False
            return True
        except Exception as e:
            print(f"{Colors.RED}❌ Error checking interface: {e}{Colors.ENDC}")
            return False
    
    def check_dependencies(self):
        """Check if required Python modules and system tools are available"""
        print(f"{Colors.CYAN}🔍 Checking dependencies...{Colors.ENDC}")
        missing_critical = []
        missing_optional = []
        
        # Check critical Python modules
        python_deps = [
            ("scapy", "scapy", True),
            ("rich", "rich", False),
            ("matplotlib", "matplotlib", True),
            ("yaml", "pyyaml", True),
            ("reportlab", "reportlab", False)
        ]
        
        for module_name, pip_name, is_critical in python_deps:
            try:
                __import__(module_name)
            except ImportError:
                msg = f"{module_name} → pip install {pip_name}"
                if is_critical:
                    missing_critical.append(msg)
                else:
                    missing_optional.append(msg)
        
        # Check system tools
        system_tools = [
            ("ip", "iproute2", True),
            ("iw", "iw", True),
            ("nmcli", "network-manager", True),
            ("airmon-ng", "aircrack-ng", True),
            ("tcpdump", "tcpdump", False)
        ]
        
        for tool, package, is_critical in system_tools:
            result = subprocess.run(["which", tool], capture_output=True)
            if result.returncode != 0:
                msg = f"{tool} → sudo apt install {package}"
                if is_critical:
                    missing_critical.append(msg)
                else:
                    missing_optional.append(msg)
        
        # Display results
        if missing_critical:
            print(f"{Colors.RED}❌ Missing CRITICAL dependencies:{Colors.ENDC}")
            for dep in missing_critical:
                print(f"  • {dep}")
            print(f"\n{Colors.YELLOW}💡 Install all Python dependencies:{Colors.ENDC}")
            print(f"   pip install scapy matplotlib pyyaml rich reportlab\n")
            print(f"{Colors.YELLOW}💡 Install all system tools:{Colors.ENDC}")
            print(f"   sudo apt install aircrack-ng iproute2 iw network-manager\n")
            return False
        
        if missing_optional:
            print(f"{Colors.YELLOW}⚠ Missing optional dependencies:{Colors.ENDC}")
            for dep in missing_optional:
                print(f"  • {dep}")
            print(f"{Colors.DIM}  (These are optional, continuing anyway)\n{Colors.ENDC}")
        
        if not missing_critical and not missing_optional:
            print(f"{Colors.GREEN}  ✓ All dependencies found{Colors.ENDC}")
        
        return True
    
    def validate_post_auth_config(self):
        """Validate post-auth configuration before attempting connection"""
        if not self.args.post_auth:
            return True
        
        if not self.args.ssid:
            print(f"{Colors.RED}❌ Error: SSID is required for post-authentication scanning{Colors.ENDC}")
            print(f"{Colors.YELLOW}💡 Use: --ssid \"YourNetworkName\"{Colors.ENDC}")
            return False
        
        # Warn about password if not provided
        if not self.args.password:
            print(f"{Colors.YELLOW}⚠ Note: No password provided (will prompt interactively){Colors.ENDC}")
        
        # Check post-auth interface exists
        try:
            result = subprocess.run(["ip", "link", "show", self.args.post_auth_interface],
                                   capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                print(f"{Colors.RED}❌ Error: Post-auth interface '{self.args.post_auth_interface}' not found{Colors.ENDC}")
                print(f"{Colors.YELLOW}💡 Available interfaces:{Colors.ENDC}")
                # List available interfaces
                ifaces_result = subprocess.run(["ip", "link", "show"], capture_output=True, text=True)
                for line in ifaces_result.stdout.split('\n'):
                    if ':' in line and not line.startswith(' '):
                        iface_name = line.split(':')[1].strip().split('@')[0]
                        if 'wlan' in iface_name or 'wlp' in iface_name:
                            print(f"   • {iface_name}")
                return False
        except subprocess.TimeoutExpired:
            print(f"{Colors.RED}❌ Timeout checking post-auth interface{Colors.ENDC}")
            return False
        except Exception as e:
            print(f"{Colors.RED}❌ Error checking post-auth interface: {e}{Colors.ENDC}")
            return False
        
        return True
    
    def run_pre_auth_scan(self):
        """Run pre-authentication scan"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}Phase 1: Pre-Authentication Scanning{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}\n")
        
        print(f"{Colors.YELLOW}📡 Starting passive network scan...{Colors.ENDC}")
        print(f"{Colors.DIM}Interface: {self.args.interface}{Colors.ENDC}")
        print(f"{Colors.DIM}Duration: {self.args.scan_time} seconds{Colors.ENDC}")
        print(f"{Colors.DIM}Output: {self.scan_file}{Colors.ENDC}")
        if self.pcap_file:
            print(f"{Colors.DIM}PCAP: {self.pcap_file}{Colors.ENDC}")
        print(f"{Colors.DIM}Press Ctrl+C to stop early{Colors.ENDC}\n")
        
        # Verify wifi_sniffer.py exists
        sniffer_path = self.project_dir / "wifi_sniffer.py"
        if not sniffer_path.exists():
            print(f"{Colors.RED}❌ Error: wifi_sniffer.py not found at {sniffer_path}{Colors.ENDC}")
            print(f"{Colors.YELLOW}💡 Ensure all project files are in: {self.project_dir}{Colors.ENDC}")
            return False
        
        cmd = [
            "python3", str(sniffer_path),
            "--iface", self.args.interface,
            "--out", str(self.scan_file)
        ]
        
        if self.pcap_file:
            cmd.extend(["--pcap", str(self.pcap_file)])
        
        try:
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            # Launch live dashboard if requested
            dashboard_process = None
            if self.args.dashboard:
                dashboard_path = self.project_dir / "wifi_dashboard.py"
                if dashboard_path.exists():
                    try:
                        # Give sniffer a moment to create initial data
                        time.sleep(2)
                        print(f"\n{Colors.CYAN}📊 Launching live dashboard...{Colors.ENDC}")
                        print(f"{Colors.GREEN}✓ Dashboard will update in real-time as networks are detected{Colors.ENDC}")
                        print(f"{Colors.DIM}Press Ctrl+C to stop scan and exit tool{Colors.ENDC}\n")
                        dashboard_cmd = [
                            "python3", str(dashboard_path),
                            "--scan-file", str(self.scan_file)
                        ]
                        # Let dashboard show in terminal (don't suppress output)
                        dashboard_process = subprocess.Popen(
                            dashboard_cmd,
                            stdin=subprocess.DEVNULL
                        )
                    except Exception as e:
                        print(f"{Colors.YELLOW}⚠ Could not launch dashboard: {e}{Colors.ENDC}\n")
            
            # Progress indicator
            for remaining in range(self.args.scan_time, 0, -5):
                if process.poll() is not None:
                    break
                print(f"\r{Colors.CYAN}⌛ Scanning... {remaining}s remaining{Colors.ENDC}", end="", flush=True)
                time.sleep(5)
            
            print(f"\r{Colors.CYAN}⌛ Finalizing scan...{Colors.ENDC}" + " " * 30)
            process.terminate()
            process.wait(timeout=5)
            
            # Stop live-updating dashboard
            if dashboard_process:
                try:
                    dashboard_process.terminate()
                    dashboard_process.wait(timeout=2)
                except Exception:
                    pass
                
                # Relaunch dashboard in "keep-visible" mode to show final results
                try:
                    print(f"\n{Colors.CYAN}📊 Displaying final scan results...{Colors.ENDC}")
                    dashboard_cmd = [
                        "python3", str(dashboard_path),
                        "--scan-file", str(self.scan_file),
                        "--keep-visible"
                    ]
                    result = subprocess.run(dashboard_cmd, timeout=10)
                    print()  # Add spacing after dashboard display
                except Exception as e:
                    print(f"{Colors.YELLOW}⚠ Could not display final dashboard: {e}{Colors.ENDC}")
            
            if process.returncode not in (0, None, -15):  # -15 is SIGTERM
                print(f"\n{Colors.YELLOW}⚠ Pre-auth scan exited with code {process.returncode}{Colors.ENDC}")
                stderr_output = process.stderr.read().decode() if process.stderr else ""
                if stderr_output:
                    print(f"{Colors.RED}Error output: {stderr_output[:500]}{Colors.ENDC}")
            else:
                print(f"\n{Colors.GREEN}✓ Pre-authentication scan complete{Colors.ENDC}")
            
            # Verify scan file was created
            if not self.scan_file.exists():
                print(f"{Colors.RED}❌ Error: Scan file was not created{Colors.ENDC}")
                print(f"{Colors.YELLOW}💡 Check if wifi_sniffer.py exists and interface is in monitor mode{Colors.ENDC}")
                return False
            
            # Analyze results
            self._analyze_pre_auth_results()
            self.scan_stats["pre_auth_complete"] = True
            return True
            
        except subprocess.TimeoutExpired:
            process.kill()
            print(f"\n{Colors.YELLOW}⚠ Scan forcefully stopped{Colors.ENDC}")
            return True
        except KeyboardInterrupt:
            process.terminate()
            process.wait(timeout=2)
            print(f"\n{Colors.YELLOW}⚠ Scan interrupted by user{Colors.ENDC}")
            return True
        except Exception as e:
            print(f"\n{Colors.RED}❌ Pre-auth scan failed: {e}{Colors.ENDC}")
            return False
    
    def _analyze_pre_auth_results(self):
        """Analyze pre-auth scan results and display summary"""
        if not self.scan_file.exists():
            return
        
        try:
            networks = set()
            risk_counts = {"High": 0, "Medium": 0, "Low": 0, "Unknown": 0}
            
            with open(self.scan_file, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        bssid = entry.get("bssid")
                        if bssid:
                            networks.add(bssid)
                            risk = entry.get("risk", "Unknown")
                            risk_counts[risk] = risk_counts.get(risk, 0) + 1
                    except:
                        continue
            
            self.scan_stats["networks_found"] = len(networks)
            print(f"\n{Colors.BOLD}Scan Summary:{Colors.ENDC}")
            print(f"  📡 Networks detected: {Colors.CYAN}{len(networks)}{Colors.ENDC}")
            if risk_counts["High"] > 0:
                print(f"  {Colors.RED}⚠ High risk: {risk_counts['High']}{Colors.ENDC}")
            if risk_counts["Medium"] > 0:
                print(f"  {Colors.YELLOW}⚠ Medium risk: {risk_counts['Medium']}{Colors.ENDC}")
            if risk_counts["Low"] > 0:
                print(f"  {Colors.GREEN}✓ Low risk: {risk_counts['Low']}{Colors.ENDC}")
                
        except Exception as e:
            print(f"{Colors.DIM}  (Could not analyze results: {e}){Colors.ENDC}")
    
    def run_post_auth_scan(self):
        """Run post-authentication scan"""
        if not self.args.post_auth:
            print(f"\n{Colors.DIM}Skipping post-authentication scan (not requested){Colors.ENDC}")
            return True
        
        if not self.args.ssid:
            print(f"\n{Colors.YELLOW}⚠ Skipping post-auth: SSID is required{Colors.ENDC}")
            return False
        
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}Phase 2: Post-Authentication Scanning{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}\n")

        # Check if interface is actually in monitor mode (should be in managed mode)
        try:
            import subprocess
            mode_check = subprocess.run(['iwconfig', self.args.post_auth_interface], 
                                       capture_output=True, text=True, timeout=5)
            if "Mode:Monitor" in mode_check.stdout:
                print(f"{Colors.YELLOW}⚠ The post-auth interface is in monitor mode ({self.args.post_auth_interface}). Use a managed mode interface.{Colors.ENDC}")
        except Exception:
            pass
        
        print(f"{Colors.CYAN}🔗 Connecting to network: {Colors.BOLD}{self.args.ssid}{Colors.ENDC}")
        print(f"{Colors.DIM}Interface: {self.args.post_auth_interface}{Colors.ENDC}")
        print(f"{Colors.DIM}Active scanning: {'Yes' if self.args.active else 'No'}{Colors.ENDC}")
        print(f"{Colors.DIM}Output: {self.post_auth_file}{Colors.ENDC}\n")
        
        # Verify wifi_post_auth.py exists
        post_auth_path = self.project_dir / "wifi_post_auth.py"
        if not post_auth_path.exists():
            print(f"{Colors.RED}❌ Error: wifi_post_auth.py not found at {post_auth_path}{Colors.ENDC}")
            return False
        
        # Prompt for password if not provided
        password = self.args.password
        if not password:
            import getpass
            try:
                password = getpass.getpass(f"{Colors.CYAN}🔐 Enter password for {self.args.ssid}: {Colors.ENDC}")
                if not password:
                    print(f"{Colors.RED}❌ Password is required for post-auth scanning{Colors.ENDC}")
                    return False
            except (KeyboardInterrupt, EOFError):
                print(f"\n{Colors.YELLOW}⚠ Password input cancelled{Colors.ENDC}")
                return False
        
        cmd = [
            "python3", str(post_auth_path),
            "--ssid", self.args.ssid,
            "--interface", self.args.post_auth_interface,
            "--out", str(self.post_auth_file)
        ]

        if password:
            cmd.extend(["--password", password])
        
        if self.args.active:
            cmd.append("--active")
        
        if self.args.skip_warning:
            cmd.append("--skip-warning")
        
        try:
            result = subprocess.run(cmd, timeout=self.args.timeout)
            if result.returncode == 0:
                print(f"\n{Colors.GREEN}✓ Post-authentication scan complete{Colors.ENDC}")
                self._analyze_post_auth_results()
                self.scan_stats["post_auth_complete"] = True
                return True
            else:
                print(f"\n{Colors.RED}❌ Post-auth scan failed with code {result.returncode}{Colors.ENDC}")
                return False
        except subprocess.TimeoutExpired:
            print(f"\n{Colors.RED}❌ Post-auth scan timed out after {self.args.timeout}s{Colors.ENDC}")
            print(f"{Colors.YELLOW}💡 Tip: Try increasing timeout with --timeout <seconds>{Colors.ENDC}")
            return False
        except KeyboardInterrupt:
            print(f"\n{Colors.YELLOW}⚠ Post-auth scan interrupted by user{Colors.ENDC}")
            return False
        except Exception as e:
            print(f"\n{Colors.RED}❌ Post-auth scan error: {e}{Colors.ENDC}")
            return False
    
    def _analyze_post_auth_results(self):
        """Analyze post-auth scan results and display summary"""
        if not self.post_auth_file.exists():
            return
        
        try:
            with open(self.post_auth_file, 'r') as f:
                data = json.load(f)
            
            devices = data.get("devices", [])
            vulns = data.get("vulnerabilities", [])
            high_vulns = sum(1 for v in vulns if v.get("severity") == "High")
            med_vulns = sum(1 for v in vulns if v.get("severity") == "Medium")
            
            self.scan_stats["devices_found"] = len(devices)
            self.scan_stats["vulnerabilities"] = len(vulns)
            
            print(f"\n{Colors.BOLD}Post-Auth Summary:{Colors.ENDC}")
            print(f"  💻 Devices found: {Colors.CYAN}{len(devices)}{Colors.ENDC}")
            if high_vulns > 0:
                print(f"  {Colors.RED}⚠ High-severity vulnerabilities: {high_vulns}{Colors.ENDC}")
            if med_vulns > 0:
                print(f"  {Colors.YELLOW}⚠ Medium-severity vulnerabilities: {med_vulns}{Colors.ENDC}")
            if not vulns:
                print(f"  {Colors.GREEN}✓ No critical vulnerabilities detected{Colors.ENDC}")
                
        except Exception as e:
            print(f"{Colors.DIM}  (Could not analyze results: {e}){Colors.ENDC}")
    
    def generate_reports(self):
        """Generate comprehensive reports"""
        if not self.args.report:
            print(f"\n{Colors.DIM}Skipping report generation (not requested){Colors.ENDC}")
            return True
        
        # Verify scan data exists
        if not self.scan_file.exists():
            print(f"\n{Colors.RED}❌ Cannot generate reports: No scan data found{Colors.ENDC}")
            return False
        
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}Phase 3: Report Generation{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}\n")
        
        success = True
        
        # Generate pre-auth report
        print(f"{Colors.CYAN}📊 Generating pre-authentication report...{Colors.ENDC}")
        print(f"{Colors.DIM}Pre-auth data: {self.scan_file}{Colors.ENDC}")
        print(f"{Colors.DIM}Output directory: {self.report_dir}{Colors.ENDC}\n")
        
        report_gen_path = self.project_dir / "wifi_report_generator.py"
        if not report_gen_path.exists():
            print(f"{Colors.RED}❌ Error: wifi_report_generator.py not found{Colors.ENDC}")
            return False
        
        cmd = [
            "python3", str(report_gen_path),
            "--pre-auth", str(self.scan_file),
            "--output-dir", str(self.report_dir)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=False)
            if result.returncode == 0:
                print(f"\n{Colors.GREEN}✓ Pre-authentication report generated{Colors.ENDC}")
                self._list_generated_reports()
            else:
                print(f"\n{Colors.YELLOW}⚠ Pre-auth report generation completed with warnings{Colors.ENDC}")
                success = False
        except Exception as e:
            print(f"\n{Colors.RED}❌ Pre-auth report generation error: {e}{Colors.ENDC}")
            success = False
        
        # Generate post-auth report if data exists
        if self.post_auth_file.exists() and self.args.post_auth:
            print(f"\n{Colors.CYAN}📊 Generating post-authentication report...{Colors.ENDC}")
            print(f"{Colors.DIM}Post-auth data: {self.post_auth_file}{Colors.ENDC}")
            print(f"{Colors.DIM}Output directory: {self.post_auth_report_dir}{Colors.ENDC}\n")
            
            post_auth_report_gen = self.project_dir / "wifi_post_auth_report.py"
            if not post_auth_report_gen.exists():
                print(f"{Colors.YELLOW}⚠ wifi_post_auth_report.py not found, skipping post-auth report{Colors.ENDC}")
            else:
                cmd = [
                    "python3", str(post_auth_report_gen),
                    "--ndjson", str(self.post_auth_file),
                    "--output-dir", str(self.post_auth_report_dir)
                ]
                
                # Add summary file if it exists
                if self.post_auth_summary.exists():
                    cmd.extend(["--summary", str(self.post_auth_summary)])
                
                try:
                    result = subprocess.run(cmd, capture_output=False)
                    if result.returncode == 0:
                        print(f"\n{Colors.GREEN}✓ Post-authentication report generated{Colors.ENDC}")
                        self._list_post_auth_reports()
                    else:
                        print(f"\n{Colors.YELLOW}⚠ Post-auth report generation completed with warnings{Colors.ENDC}")
                except Exception as e:
                    print(f"\n{Colors.RED}❌ Post-auth report generation error: {e}{Colors.ENDC}")
        
        self.scan_stats["reports_generated"] = True
        return success
    
    def _list_generated_reports(self):
        """List all generated report files"""
        if not self.report_dir.exists():
            return
        
        print(f"\n{Colors.BOLD}Pre-Auth Scan Reports:{Colors.ENDC}")
        for file in sorted(self.report_dir.iterdir()):
            if file.is_file():
                size = file.stat().st_size
                size_str = f"{size / 1024:.1f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.1f} MB"
                print(f"  📝 {file.name} ({size_str})")
    
    def _list_post_auth_reports(self):
        """List generated post-auth report files"""
        if not self.post_auth_report_dir.exists():
            return
        
        print(f"\n{Colors.BOLD}Post-Auth Scan Reports:{Colors.ENDC}")
        for file in sorted(self.post_auth_report_dir.iterdir()):
            if file.is_file():
                size = file.stat().st_size
                size_str = f"{size / 1024:.1f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.1f} MB"
                print(f"  📝 {file.name} ({size_str})")
    
    def launch_dashboard(self):
        """Launch real-time dashboard"""
        if not self.args.dashboard:
            return
        
        if not self.scan_file.exists():
            print(f"\n{Colors.YELLOW}⚠ No scan data available for dashboard{Colors.ENDC}")
            return
        
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}Launching Dashboard{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.ENDC}\n")
        
        # Verify wifi_dashboard.py exists
        dashboard_path = self.project_dir / "wifi_dashboard.py"
        if not dashboard_path.exists():
            print(f"{Colors.RED}❌ Error: wifi_dashboard.py not found at {dashboard_path}{Colors.ENDC}")
            return
        
        print(f"{Colors.CYAN}📄 Loaded scan data: {self.scan_stats['networks_found']} networks{Colors.ENDC}")
        print(f"{Colors.DIM}Press Ctrl+C to exit dashboard{Colors.ENDC}\n")
        
        cmd = [
            "python3", str(dashboard_path),
            "--scan-file", str(self.scan_file)
        ]
        
        try:
            subprocess.run(cmd)
        except KeyboardInterrupt:
            print(f"\n{Colors.YELLOW}⏸  Dashboard closed{Colors.ENDC}")
        except Exception as e:
            print(f"\n{Colors.RED}❌ Dashboard error: {e}{Colors.ENDC}")
    
    def print_summary(self):
        """Print final summary"""
        end_time = datetime.now()
        duration = (end_time - self.scan_stats["start_time"]).total_seconds()
        
        print(f"\n{Colors.BOLD}{Colors.GREEN}{'='*70}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.GREEN}✓ WiFi Security Analysis Complete!{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.GREEN}{'='*70}{Colors.ENDC}\n")
        
        print(f"{Colors.BOLD}Workflow Summary:{Colors.ENDC}")
        print(f"  ⏱️  Total duration: {Colors.CYAN}{duration:.1f}s{Colors.ENDC}")
        print(f"  📡 Networks detected: {Colors.CYAN}{self.scan_stats['networks_found']}{Colors.ENDC}")
        if self.scan_stats["post_auth_complete"]:
            print(f"  💻 Devices found: {Colors.CYAN}{self.scan_stats['devices_found']}{Colors.ENDC}")
            if self.scan_stats["vulnerabilities"] > 0:
                print(f"  {Colors.YELLOW}⚠ Vulnerabilities: {self.scan_stats['vulnerabilities']}{Colors.ENDC}")
        print()
        
        print(f"{Colors.BOLD}Results Location:{Colors.ENDC}")
        print(f"  {Colors.CYAN}📂 {self.results_dir}{Colors.ENDC}")
        print(f"  {Colors.DIM}   Scan ID: {self.timestamp_str}{Colors.ENDC}\n")
        print(f"  {Colors.DIM}   Timestamp: {self.report_timestamp}{Colors.ENDC}\n")
        
        print(f"{Colors.BOLD}Generated Files:{Colors.ENDC}")
        if self.scan_file.exists():
            size = self.scan_file.stat().st_size / 1024
            print(f"  {Colors.GREEN}✓{Colors.ENDC} Pre-auth scan: {self.scan_file.name} ({size:.1f} KB)")
        if self.pcap_file and self.pcap_file.exists():
            size = self.pcap_file.stat().st_size / (1024 * 1024)
            print(f"  {Colors.GREEN}✓{Colors.ENDC} PCAP capture: {self.pcap_file.name} ({size:.2f} MB)")
        if self.post_auth_file.exists():
            size = self.post_auth_file.stat().st_size / 1024
            print(f"  {Colors.GREEN}✓{Colors.ENDC} Post-auth scan: {self.post_auth_file.name} ({size:.1f} KB)")
        if self.report_dir.exists():
            file_count = len(list(self.report_dir.iterdir()))
            print(f"  {Colors.GREEN}✓{Colors.ENDC} Reports: {self.report_dir.name}/ ({file_count} files)")
        
        print(f"\n{Colors.BOLD}Next Steps:{Colors.ENDC}")
        if self.report_dir.exists():
            html_report = self.report_dir / "wifi_security_report.html"
            if html_report.exists():
                print(f"  🌐 Open report: {Colors.CYAN}open {html_report}{Colors.ENDC}")
        if not self.args.dashboard and self.scan_file.exists():
            print(f"  📊 View dashboard: {Colors.CYAN}python3 wifi_dashboard.py --scan-file {self.scan_file}{Colors.ENDC}")
        
        print(f"\n{Colors.DIM}Thank you for using WiFi Security Analyzer!{Colors.ENDC}")
        print(f"{Colors.DIM}Group D - Educational Network Security Tool{Colors.ENDC}\n")
    
    def run(self):
        """Execute complete workflow"""
        print_banner()
        
        if not self.args.skip_warning:
            print_legal_warning()
            response = input(f"{Colors.BOLD}Continue? (yes/no): {Colors.ENDC}").strip().lower()
            if response not in ['yes', 'y']:
                print(f"\n{Colors.YELLOW}Exiting...{Colors.ENDC}\n")
                return 1
        
        # Pre-flight checks
        print(f"\n{Colors.BOLD}{Colors.CYAN}Pre-Flight Checks{Colors.ENDC}")
        print(f"{Colors.DIM}{'='*70}{Colors.ENDC}")
        
        if not self.check_root():
            return 1
        
        if not self.check_interface():
            return 1
        
        if not self.validate_post_auth_config():
            return 1
        
        # Check dependencies (critical check)
        if not self.check_dependencies():
            print(f"\n{Colors.RED}❌ Cannot proceed: Missing critical dependencies{Colors.ENDC}")
            print(f"{Colors.YELLOW}💡 Install them first, then run this tool again{Colors.ENDC}\n")
            return 1
        
        print(f"\n{Colors.GREEN}✓ All pre-flight checks passed{Colors.ENDC}")
        print(f"{Colors.DIM}Results will be saved to: {self.results_dir}{Colors.ENDC}")
        
        workflow_success = True
        
        # Phase 1: Pre-authentication scan
        if not self.run_pre_auth_scan():
            print(f"\n{Colors.RED}❌ Workflow aborted: Pre-auth scan failed{Colors.ENDC}")
            return 1
        
        # Phase 2: Post-authentication scan (optional)
        if self.args.post_auth:
            if not self.run_post_auth_scan():
                print(f"\n{Colors.YELLOW}⚠ Post-auth scan failed, continuing with available data{Colors.ENDC}")
                workflow_success = False
        
        # Phase 3: Report generation (optional)
        if self.args.report:
            if not self.generate_reports():
                print(f"\n{Colors.YELLOW}⚠ Report generation had issues{Colors.ENDC}")
                workflow_success = False
        
        # Summary
        self.print_summary()
        
        # Note: Dashboard already launched during scan for live updates
        # No need to launch again here
        
        return 0 if workflow_success else 2

# ============================================================
# COMMAND LINE INTERFACE
# ============================================================
def main():
    parser = argparse.ArgumentParser(
        description=f"{Colors.BOLD}{Colors.CYAN}WiFi Security Analyzer - Complete Suite{Colors.ENDC}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
{Colors.YELLOW}Usage Examples:{Colors.ENDC}

  {Colors.BOLD}1. Basic Pre-Auth Scan Only:{Colors.ENDC}
     sudo python3 wifi_analyzer.py --interface <monitor_interface>

  {Colors.BOLD}2. Complete Assessment with Reports:{Colors.ENDC}
     sudo python3 wifi_analyzer.py --interface <monitor_interface> --post-auth \\
         --ssid MyNetwork --password MyPass --report

  {Colors.BOLD}3. Full Scan with Active Port Scanning:{Colors.ENDC}
     sudo python3 wifi_analyzer.py --interface <monitor_interface> --post-auth \\
         --ssid TestLab --password lab123 --active --report

  {Colors.BOLD}4. With Dashboard Visualization:{Colors.ENDC}
     sudo python3 wifi_analyzer.py --interface <monitor_interface> --dashboard

{Colors.RED}WARNING:{Colors.ENDC} Requires root privileges and proper authorization
        """
    )
    
    # Required arguments
    parser.add_argument("--interface", "-i", required=True,
                       help="Wireless interface in MONITOR MODE for pre-auth scan (any name, must be in monitor mode)")
    parser.add_argument("--post-auth-interface", default="wlan0",
                       help="Wireless interface in MANAGED MODE for post-auth scan (default: wlan0)")
    
    # Scan options
    parser.add_argument("--scan-time", type=int, default=60,
                       help="Pre-auth scan duration in seconds (default: 60)")
    parser.add_argument("--pcap", action="store_true",
                       help="Save packet capture (PCAP) file")
    
    # Post-authentication options
    parser.add_argument("--post-auth", action="store_true",
                       help="Enable post-authentication scanning")
    parser.add_argument("--ssid", help="Target network SSID (required for post-auth)")
    parser.add_argument("--password", help="Network password (omit to be prompted)")
    parser.add_argument("--active", action="store_true",
                       help="Enable active scanning (port scans)")
    parser.add_argument("--timeout", type=int, default=300,
                       help="Post-auth scan timeout (default: 300s)")
    
    # Report and visualization options
    parser.add_argument("--report", action="store_true",
                       help="Generate HTML/PDF reports")
    parser.add_argument("--dashboard", action="store_true",
                       help="Launch real-time dashboard after scan")
    
    # Misc options
    parser.add_argument("--skip-warning", action="store_true",
                       help="Skip legal warning (use responsibly)")
    
    args = parser.parse_args()
    
    # Validate post-auth requirements
    if args.post_auth and not args.ssid:
        parser.error("--post-auth requires --ssid")
    
    try:
        workflow = WorkflowManager(args)
        return workflow.run()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}⏸  Workflow interrupted by user{Colors.ENDC}\n")
        return 130
    except Exception as e:
        print(f"\n{Colors.RED}❌ Fatal error: {e}{Colors.ENDC}\n")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
