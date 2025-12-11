Wi-Fi Security Analyzer
Prepared by Group D

Members	Presented to
Ali Aboelela (221004293)	Dr. Mahmoud Alnaqa
Amer Ashoush (221006722)	Dr. Hesham El-Badawy
Karim Elmasry (221005999)	
Omar Hamdy (221006553)	

Problem & Motivation

Problem
Most Wi-Fi analysis tools are expensive, closed source, or overly complex for educational use.
Need
Laboratory environments require a lightweight tool capable of analyzing access point (AP) security both before and after authentication.
Goal
Develop a reproducible, low‑cost, script‑based Wi-Fi analyzer using the Alfa AWUS1900 adapter.

Scope & Ethics
- Educational / classroom and lab use only
- Authorized assessments on networks you own or have written permission to test
- Passive pre-auth scanning; optional active checks post-auth
- Legal notice appears in all scripts and the orchestrator

System Overview (Quick Facts)
- OS: Kali Linux (tested)
- Scanner: Alfa AWUS1900 (monitor-mode)
- Test AP: Alfa AWUS036H (managed/AP mode)
- Pre-auth: Passive beacon/probe capture, risk scoring, NDJSON/PCAP
- Post-auth: Managed interface association, ARP discovery, optional port scan, gateway/DNS checks
- Reports: HTML/PDF with charts (risk, channel, security types, timeline)

Quick Run Recipes
- Pre-auth only: `sudo python3 wifi_analyzer.py --interface wlan0mon --scan-time 60`
- Full workflow with reports: `sudo python3 wifi_analyzer.py --interface wlan0mon --post-auth --post-auth-interface wlan0 --ssid "MyLab" --password "pass" --report`
- Post-auth active scan (prompted password): `sudo python3 wifi_analyzer.py --interface wlan0mon --post-auth --post-auth-interface wlan0 --ssid "MyLab" --active --report`
- Dashboard after scan: add `--dashboard` (copies latest NDJSON for live view)

Outputs (per run)
- `results/YYYYMMDD_HHMMSS/wifi_scan.ndjson` (pre-auth)
- `results/.../capture.pcap` (optional)
- `results/.../post_auth_scan.json` (post-auth)
- `results/.../reports/` → `wifi_security_report.html`, `wifi_security_report.pdf` (if reportlab), charts PNGs

Scope Boundaries
- Educational and permitted networks only; no unauthorized scanning
- Post-auth active checks are limited to common TCP ports; rate politely in shared labs
- No automated credential attacks or deauth; focus is visibility and posture
 
Taxonomy of Existing Solutions & Gaps

1. Offensive / Pentest Wi-Fi Toolkits
Examples: Kismet, Wireshark, Aircrack-ng, airgeddon, Reaver, Wifite, Bettercap, Kali Wi-Fi tools.
•	Focus: Sniffing, attacking, credential capture, password cracking, Evil Twin, etc.
•	Strengths: Very powerful for real offensive work; huge ecosystem; battle-tested in pentests.
•	Weaknesses: Steep learning curve, fragmented UX, little structured “risk report” or pedagogy.
Comparison to our system
•	They are more powerful for real attacks; we are more constrained but safer and easier for students.
•	They are toolkits requiring expertise; we can wrap a guided workflow and simpler UI.
•	For a serious red-team engagement, they win; for teaching fundamentals and small-lab audits, our system is friendlier and less overwhelming.
 
2. Wi-Fi Design / Survey / Optimization Suites
Examples: Ekahau, TamoGraph, NetSpot, iBwave Wi-Fi.
•	Focus: RF planning, site surveys, heatmaps, AP placement, channel planning, performance tuning.
•	Strengths: Excellent visualization, controller integration, used in large enterprises.
•	Weaknesses: Expensive, proprietary, heavy; security checks are often basic (open/WEP, weak PSK, etc.).
Comparison to our system
•	They dominate RF design; we basically don’t compete there.
•	Our strength is security-focused scanning and simple risk scoring, not professional RF planning.
•	For a university lab or small office with no Ekahau budget, our system can cover “is my Wi-Fi horribly misconfigured?” while they can’t justify the cost.
 
3. Enterprise WLAN Management & Monitoring Platforms
Examples: Cisco Catalyst/DNA Center, Aruba AirWave/Central, Juniper Mist, RUCKUS SmartZone.
•	Focus: Centralized management of thousands of APs, policy, monitoring, assurance.
•	Strengths: Deep integration with vendor hardware; configuration, monitoring, some security analytics.
•	Weaknesses: Vendor-locked, complex, expensive; overkill for small labs or classrooms.
Comparison to our system
•	They are full management stacks; we are just a scanner and analyzer.
•	They assume you already own their ecosystem; we’re vendor-agnostic and run on cheap hardware.
•	For an enterprise WLAN, they are mandatory; for a student lab or small independent network, our system is realistic where those platforms are not.
 
4. Cloud-Managed Wi-Fi Platforms
Examples: Cisco Meraki, Ubiquiti UniFi, TP-Link Omada, Aruba Central Cloud.
•	Focus: “Wi-Fi as a service” – cloud dashboard for config, monitoring, basic security, logs.
•	Strengths: Easy centralized management, good UX, basic rogue AP / open network detection.
•	Weaknesses: Hardware lock-in, ongoing subscription, security view is limited and vendor-defined.
Comparison to our system
•	They own both the hardware and the dashboard; we just observe and analyze any AP we can see/authenticate to.
•	They are better for day-to-day operations; we are better as an independent teaching and assessment tool.
•	Our open source model lets students look at the code and extend it; theirs is a black box.
 
5. Network / OT Anomaly-Detection Platforms
Examples: Darktrace, Nozomi, Claroty, Armis, similar NDR/OT tools.
•	Focus: Behavioral anomaly detection, lateral movement, IoT/OT threats, full-network visibility.
•	Strengths: Strong post-compromise and behavioral analytics; integrates multiple data sources.
•	Weaknesses: Very expensive, complex to deploy, usually not Wi-Fi-specific, closed.
Comparison to our system
•	They do advanced ML/behavior analytics across whole networks; we do targeted Wi-Fi posture and basic post-auth checks.
•	They’re designed for large enterprises and critical infrastructure; we’re accessible to students and small labs.
•	Our value is simplicity and transparency, not “AI magic” across massive data.
 
6. Lightweight / Consumer Wi-Fi Analyzers
Examples: Wifi Analyzer apps, inSSIDer, Acrylic WiFi, simple channel scanners.
•	Focus: Visualize SSIDs, channels, RSSI, and basic security type.
•	Strengths: Easy to use, cheap or free, good for “pick a better channel” and quick checks.
•	Weaknesses: Shallow security view, no automation, no authenticated scanning, no real reporting.
Comparison to our system
•	Functionally closest to our pre-auth scan, but we add scripting, automation, and post-auth checks.
•	They are tools for hobbyists and basic troubleshooting; we aim at structured labs and repeatable security exercises.
•	Our risk scoring and educational reports can be much richer than “this network is open/WEP”.
 
7. Academic / Educational Wi-Fi Security Frameworks
Examples: Lab setups bundling Kismet/Aircrack/Reaver with scripts and worksheets.
•	Focus: Teaching Wi-Fi attacks and defenses in a controlled environment.
•	Strengths: Align with courses, often provide lab manuals and datasets.
•	Weaknesses: Usually ad-hoc, poorly maintained, not packaged as a reusable tool, limited UI.
Comparison to our system
•	Same target audience (students, labs), but we can offer a cleaner, reusable tool rather than one-off scripts.
•	Our design can emphasize safe defaults (no irresponsible attack automation by default), while still demonstrating concepts.
•	If we document the code and provide lab scenarios, we can effectively be a modern, maintained alternative to many of these “glue” frameworks.
 
Net result:
•	They win on scale, features, and commercial polish.
•	Your system wins on openness, simplicity, and being realistic for education and small labs with no budget and mixed hardware.

Our Approach
System Design
-	Runs entirely on Kali Linux using the Alfa AWUS1900 adapter.
-	Supports both monitor and managed modes.
-	Test AP uses Alfa AWUS036H (managed/AP mode) in lab scenarios.
Capabilities
-	Generates structured reports including tables, logs, and PCAP files.
Implements Python-based scripts that perform
•	Passive scanning and pre‑authentication risk analysis  
•	Authentication using a known password  
•	Post‑authentication scanning and further security checks  
•	Automated reporting

 
System & Communication Flow

Components
1. AWUS1900 Wireless Adapter  (The Scanner)
2. Host Laptop Running Kali Linux  
3. Target Access Point (AP)
Communication Flow Summary
The AWUS1900 captures wireless traffic, the laptop processes and analyzes it using custom scripts, and the target AP is assessed for pre‑ and post‑authentication vulnerabilities.
 

 
Flowchart of Scanning Process
The flow is linear and represents the full lifecycle of your Wi-Fi assessment workflow:
1.	Passive scan + pre-auth risk analysis
The system listens for beacon/probe traffic without connecting. It collects SSIDs, BSSIDs, channels, RSSI, and security types, then performs a risk score (e.g., open networks, weak encryption, suspicious duplicates).
2.	Authenticate with known password
After selecting a target AP, the tool connects using credentials provided by the user. This moves the process from passive observation to active testing.
3.	Post-auth scans and checks
Once connected, internal assessments run: network discovery, device enumeration, basic configuration checks, insecure services, and other post-auth weaknesses.
4.	Report
Results from pre-auth and post-auth phases are combined into a single output summarizing findings, risks, and recommended fixes.

Flow Diagrams (Detailed in `docs/flow_diagrams/`)
- Pre-auth: monitor-mode capture → parse SSID/BSSID/channel/RSSI → detect security → risk score → NDJSON/PCAP → channel stats summary.
- Post-auth: nmcli connect → DHCP/gateway/DNS capture → ARP host discovery → optional port scan → gateway checks → vulnerability flags → JSON output.
- Reporting: load NDJSON + JSON → compute distributions → generate charts → build HTML/PDF reports.
 

Script Sample Overview
The tool uses Python to automate scanning, packet capturing, and report generation.

Libraries Used in Pre-Authentication Scan

1. json – for writing structured data files  
2. time – for generating timestamps  
3. argparse – for handling command‑line arguments  
4. os – for file and directory handling  
5. signal – for interrupt handling  
6. statistics.mean – for calculating signal averages  
7. scapy.all – for capturing wireless packets


Output of Pre-Authentication Scan

The scan produces the following information for each detected network:
- SSID: Network name  
- BSSID: Access point MAC address  
- CH: Wi‑Fi channel  
- RSSI: Signal strength  
- Security: Encryption type (e.g., WPA2, WPA3)  
- Risk Level: Security rating based on encryption and configuration  

Analysis & Overview

Interpretation of Results:
- High-risk networks include Open and WEP-protected access points.
- Duplicate SSIDs may indicate misconfiguration or potential malicious activity.
- Weak RSSI indicates poor coverage.
- Overlapping channels result in interference and performance degradation.

Post-Authentication Outputs
- Connection info: IP, gateway, DNS, MAC
- Devices: IP, MAC, vendor, hostname, open ports (optional)
- Gateway findings: reachable, admin ports (HTTP/HTTPS), services
- Vulnerabilities: insecure protocols, HTTP-only admin, DNS issues
- Recommendations: prioritized by severity

Automated Reporting
- HTML report with executive summary, visuals (risk/channel/security charts), network tables, vulnerabilities, and recommendations
- PDF report (if reportlab installed) with summarized visuals and key tables
- Charts: risk distribution, channel congestion, security types, timeline placeholder


Wi-Fi Security Analyzer
Prepared by Group D

Members	Presented to
Ali Aboelela (221004293)	Dr. Mahmoud Alnaqa
Amer Ashoush (221006722)	Dr. Hesham El-Badawy
Karim Elmasry (221005999)	
Omar Hamdy (221006553)	
Abstract
This project delivers a lightweight, script-based Wi-Fi security analyzer designed for educational environments and small laboratories that cannot rely on expensive, proprietary, or overly complex commercial tools. The system uses the Alfa AWUS1900 adapter on Kali Linux to perform passive pre-authentication scanning, active authentication with known credentials, and post-authentication security checks. It produces structured, reproducible reports that highlight misconfigurations, weak encryption, duplicate SSIDs, insecure services, and overall Wi-Fi posture. Compared with existing solutions, ranging from offensive pentesting suites to enterprise WLAN management platforms, this tool prioritizes openness, simplicity, and accessibility rather than large-scale automation or advanced attack capabilities. Its primary value is pedagogical: enabling students to observe real Wi-Fi behavior, assess risks, and understand both pre- and post-auth attack surfaces without the heavy overhead of commercial ecosystems. The resulting analyzer is low-cost, vendor-agnostic, transparent, and reproducible, addressing a clear gap in educational security tooling while providing enough technical depth to support meaningful Wi-Fi security labs and small-scale audits.

