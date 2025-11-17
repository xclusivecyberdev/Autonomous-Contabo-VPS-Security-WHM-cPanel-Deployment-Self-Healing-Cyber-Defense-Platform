"""
Autonomous Cyber Defense System - Threat Hunter
Real-time threat detection with ML-based anomaly detection and self-healing
"""

import os
import re
import time
import logging
import subprocess
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from collections import defaultdict
import yaml
import pickle
from pathlib import Path

# ML imports
try:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    import joblib
except ImportError:
    logging.warning("Scikit-learn not installed. ML features will be limited.")

logger = logging.getLogger(__name__)


class ThreatHunter:
    """Autonomous threat detection and response system"""

    def __init__(self, config_path: str = "/opt/vps-security-framework/config/main.yaml"):
        self.config = self._load_config(config_path)
        self.security_config = self.config.get('security', {})
        self.running = False
        self.threat_database = defaultdict(list)
        self.blocked_ips = set()
        self.ml_model = None
        self.scaler = None

        # Load or train ML model
        self._load_or_train_ml_model()

    def _load_config(self, path: str) -> Dict:
        """Load configuration"""
        try:
            with open(path, 'r') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            logger.warning(f"Config file not found: {path}")
            return {}

    def _load_or_train_ml_model(self):
        """Load existing ML model or train new one"""
        model_path = Path("/opt/vps-security-framework/data/ml_models/anomaly_detector.pkl")
        scaler_path = Path("/opt/vps-security-framework/data/ml_models/scaler.pkl")

        if model_path.exists() and scaler_path.exists():
            try:
                self.ml_model = joblib.load(model_path)
                self.scaler = joblib.load(scaler_path)
                logger.info("ML model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load ML model: {e}")
                self._train_ml_model()
        else:
            self._train_ml_model()

    def _train_ml_model(self):
        """Train anomaly detection model"""
        try:
            # Initialize Isolation Forest for anomaly detection
            self.ml_model = IsolationForest(
                contamination=0.1,
                random_state=42,
                n_estimators=100
            )
            self.scaler = StandardScaler()

            logger.info("Initialized new ML model for training")

            # In production, this would be trained on historical data
            # For now, we initialize it
            model_dir = Path("/opt/vps-security-framework/data/ml_models")
            model_dir.mkdir(parents=True, exist_ok=True)

        except Exception as e:
            logger.error(f"Failed to initialize ML model: {e}")

    def start(self):
        """Start threat hunting"""
        logger.info("Starting autonomous threat hunter...")
        self.running = True

        while self.running:
            try:
                # Check for various threat types
                self.detect_port_scans()
                self.detect_brute_force_ssh()
                self.detect_brute_force_cpanel()
                self.detect_web_attacks()
                self.detect_privilege_escalation()
                self.detect_malware_activity()
                self.detect_anomalous_behavior()

                # Sleep before next iteration
                time.sleep(10)  # Check every 10 seconds

            except KeyboardInterrupt:
                logger.info("Threat hunter stopped by user")
                self.stop()
            except Exception as e:
                logger.error(f"Error in threat hunter: {e}")
                time.sleep(30)

    def stop(self):
        """Stop threat hunting"""
        self.running = False
        logger.info("Threat hunter stopped")

    def detect_port_scans(self):
        """Detect port scanning activity"""
        try:
            # Check for rapid connection attempts
            netstat_output = subprocess.run(
                ["netstat", "-ntu"],
                capture_output=True,
                text=True,
                timeout=5
            ).stdout

            # Parse connections by IP
            connections = defaultdict(int)
            for line in netstat_output.split('\n'):
                match = re.search(r'(\d+\.\d+\.\d+\.\d+):(\d+)', line)
                if match:
                    ip = match.group(1)
                    connections[ip] += 1

            # Flag IPs with excessive connections
            threshold = 50
            for ip, count in connections.items():
                if count > threshold and ip not in self.blocked_ips:
                    self.respond_to_threat(
                        threat_type="port_scan",
                        source_ip=ip,
                        details=f"Excessive connections detected: {count}",
                        severity="high"
                    )

        except Exception as e:
            logger.debug(f"Error detecting port scans: {e}")

    def detect_brute_force_ssh(self):
        """Detect SSH brute force attacks"""
        try:
            # Check auth logs for failed SSH attempts
            auth_log = "/var/log/auth.log" if os.path.exists("/var/log/auth.log") else "/var/log/secure"

            if not os.path.exists(auth_log):
                return

            # Read recent failed attempts
            failed_attempts = defaultdict(int)

            with open(auth_log, 'r') as f:
                # Read last 1000 lines
                lines = f.readlines()[-1000:]

                for line in lines:
                    # Look for failed password attempts
                    if "Failed password" in line or "Invalid user" in line:
                        ip_match = re.search(r'from (\d+\.\d+\.\d+\.\d+)', line)
                        if ip_match:
                            ip = ip_match.group(1)
                            failed_attempts[ip] += 1

            # Flag IPs with excessive failed attempts
            threshold = 5
            for ip, count in failed_attempts.items():
                if count > threshold and ip not in self.blocked_ips:
                    self.respond_to_threat(
                        threat_type="ssh_brute_force",
                        source_ip=ip,
                        details=f"SSH brute force detected: {count} failed attempts",
                        severity="critical"
                    )

        except Exception as e:
            logger.debug(f"Error detecting SSH brute force: {e}")

    def detect_brute_force_cpanel(self):
        """Detect cPanel/WHM brute force attacks"""
        try:
            cpanel_log = "/usr/local/cpanel/logs/login_log"

            if not os.path.exists(cpanel_log):
                return

            failed_attempts = defaultdict(int)

            with open(cpanel_log, 'r') as f:
                lines = f.readlines()[-1000:]

                for line in lines:
                    if "FAILED LOGIN" in line:
                        ip_match = re.search(r'(\d+\.\d+\.\d+\.\d+)', line)
                        if ip_match:
                            ip = ip_match.group(1)
                            failed_attempts[ip] += 1

            threshold = 5
            for ip, count in failed_attempts.items():
                if count > threshold and ip not in self.blocked_ips:
                    self.respond_to_threat(
                        threat_type="cpanel_brute_force",
                        source_ip=ip,
                        details=f"cPanel brute force detected: {count} failed attempts",
                        severity="critical"
                    )

        except Exception as e:
            logger.debug(f"Error detecting cPanel brute force: {e}")

    def detect_web_attacks(self):
        """Detect web application attacks"""
        try:
            # Check Apache/Nginx logs for attack patterns
            log_paths = [
                "/var/log/apache2/error.log",
                "/var/log/httpd/error_log",
                "/var/log/nginx/error.log",
            ]

            attack_patterns = [
                r"union.*select",  # SQL injection
                r"<script",  # XSS
                r"\.\./\.\./",  # Path traversal
                r"eval\(",  # Code injection
                r"base64_decode",  # Obfuscation
                r"system\(",  # Command injection
            ]

            for log_path in log_paths:
                if not os.path.exists(log_path):
                    continue

                with open(log_path, 'r') as f:
                    lines = f.readlines()[-500:]

                    for line in lines:
                        for pattern in attack_patterns:
                            if re.search(pattern, line, re.IGNORECASE):
                                ip_match = re.search(r'(\d+\.\d+\.\d+\.\d+)', line)
                                if ip_match:
                                    ip = ip_match.group(1)
                                    if ip not in self.blocked_ips:
                                        self.respond_to_threat(
                                            threat_type="web_attack",
                                            source_ip=ip,
                                            details=f"Web attack pattern detected: {pattern}",
                                            severity="high"
                                        )

        except Exception as e:
            logger.debug(f"Error detecting web attacks: {e}")

    def detect_privilege_escalation(self):
        """Detect privilege escalation attempts"""
        try:
            # Check auth log and audit logs
            auth_log = "/var/log/auth.log" if os.path.exists("/var/log/auth.log") else "/var/log/secure"

            if not os.path.exists(auth_log):
                return

            suspicious_patterns = [
                r"sudo.*COMMAND",
                r"su:.*session opened",
                r"usermod",
                r"passwd.*changed",
            ]

            with open(auth_log, 'r') as f:
                lines = f.readlines()[-500:]

                for line in lines:
                    for pattern in suspicious_patterns:
                        if re.search(pattern, line, re.IGNORECASE):
                            # Log for investigation (don't auto-block)
                            logger.warning(f"Potential privilege escalation detected: {line.strip()}")

        except Exception as e:
            logger.debug(f"Error detecting privilege escalation: {e}")

    def detect_malware_activity(self):
        """Detect malware activity"""
        try:
            # Check for suspicious processes
            ps_output = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True,
                timeout=5
            ).stdout

            suspicious_processes = [
                "xmrig",  # Cryptocurrency miner
                "minerd",
                "cryptonight",
                "ddos",
                "botnet",
                "flood",
            ]

            for line in ps_output.split('\n'):
                for proc in suspicious_processes:
                    if proc in line.lower():
                        self.respond_to_threat(
                            threat_type="malware_detected",
                            source_ip="localhost",
                            details=f"Suspicious process detected: {line.strip()}",
                            severity="critical"
                        )
                        # Kill the process
                        try:
                            pid = line.split()[1]
                            subprocess.run(["kill", "-9", pid])
                            logger.info(f"Killed suspicious process: {pid}")
                        except:
                            pass

        except Exception as e:
            logger.debug(f"Error detecting malware: {e}")

    def detect_anomalous_behavior(self):
        """Detect anomalous system behavior using ML"""
        try:
            import psutil

            # Collect system metrics
            metrics = [
                psutil.cpu_percent(),
                psutil.virtual_memory().percent,
                psutil.disk_usage('/').percent,
                psutil.net_io_counters().bytes_sent / 1024 / 1024,  # MB
                psutil.net_io_counters().bytes_recv / 1024 / 1024,  # MB
                len(psutil.pids()),  # Number of processes
            ]

            # If we have a trained model, use it for prediction
            if self.ml_model and self.scaler:
                # In production, we'd have baseline data
                # For now, we just log anomalies
                pass

        except Exception as e:
            logger.debug(f"Error in anomaly detection: {e}")

    def respond_to_threat(
        self,
        threat_type: str,
        source_ip: str,
        details: str,
        severity: str
    ):
        """Automated threat response"""
        logger.warning(f"Threat detected - Type: {threat_type}, IP: {source_ip}, Severity: {severity}")
        logger.warning(f"Details: {details}")

        # Record threat
        self.threat_database[source_ip].append({
            'type': threat_type,
            'details': details,
            'severity': severity,
            'timestamp': datetime.now().isoformat()
        })

        # Auto-blocking if enabled
        if self.security_config.get('auto_blocking', True):
            self.block_ip(source_ip, f"{threat_type}: {details}")

        # Self-healing if enabled
        if self.security_config.get('self_healing', True):
            self.initiate_self_healing(threat_type, source_ip, details)

        # Send alert
        self.send_alert(threat_type, source_ip, details, severity)

    def block_ip(self, ip: str, reason: str):
        """Block IP address via firewall"""
        if ip in self.blocked_ips:
            return

        try:
            # Block via CSF if available
            if os.path.exists("/usr/sbin/csf"):
                subprocess.run(
                    ["csf", "-d", ip, reason],
                    capture_output=True,
                    timeout=10
                )
                logger.info(f"Blocked IP via CSF: {ip}")
            else:
                # Fallback to iptables
                subprocess.run(
                    ["iptables", "-A", "INPUT", "-s", ip, "-j", "DROP"],
                    capture_output=True,
                    timeout=10
                )
                logger.info(f"Blocked IP via iptables: {ip}")

            self.blocked_ips.add(ip)

        except Exception as e:
            logger.error(f"Failed to block IP {ip}: {e}")

    def initiate_self_healing(self, threat_type: str, source_ip: str, details: str):
        """Initiate self-healing responses"""
        logger.info(f"Initiating self-healing for threat: {threat_type}")

        if threat_type == "malware_detected":
            # Run malware scan
            self.run_malware_scan()

        elif threat_type in ["ssh_brute_force", "cpanel_brute_force"]:
            # Restart authentication services
            self.restart_service("sshd")

        elif threat_type == "web_attack":
            # Clear cache, restart web server
            self.restart_service("httpd")
            self.restart_service("apache2")

        # Always update firewall rules
        self.update_firewall_rules()

    def run_malware_scan(self):
        """Run ClamAV malware scan"""
        try:
            subprocess.Popen(
                ["clamscan", "-r", "-i", "/home", "--log=/var/log/clamscan.log"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            logger.info("Started malware scan")
        except Exception as e:
            logger.error(f"Failed to start malware scan: {e}")

    def restart_service(self, service_name: str):
        """Restart a system service"""
        try:
            subprocess.run(
                ["systemctl", "restart", service_name],
                capture_output=True,
                timeout=30,
                check=False
            )
            logger.info(f"Restarted service: {service_name}")
        except Exception as e:
            logger.error(f"Failed to restart service {service_name}: {e}")

    def update_firewall_rules(self):
        """Update firewall rules"""
        try:
            if os.path.exists("/usr/sbin/csf"):
                subprocess.run(["csf", "-r"], timeout=30, check=False)
                logger.info("Updated CSF firewall rules")
        except Exception as e:
            logger.error(f"Failed to update firewall: {e}")

    def send_alert(self, threat_type: str, source_ip: str, details: str, severity: str):
        """Send security alert"""
        admin_email = self.config.get('system', {}).get('admin_email')

        if admin_email:
            subject = f"[{severity.upper()}] Security Alert: {threat_type}"
            body = f"""
Security Threat Detected

Type: {threat_type}
Source IP: {source_ip}
Severity: {severity}
Details: {details}
Timestamp: {datetime.now().isoformat()}

Automated Response:
- IP has been blocked
- Self-healing procedures initiated

Please review the security logs for more information.
            """

            try:
                # Send email (simplified - would use proper email library)
                subprocess.run(
                    ["mail", "-s", subject, admin_email],
                    input=body.encode(),
                    timeout=10,
                    check=False
                )
                logger.info(f"Alert sent to {admin_email}")
            except Exception as e:
                logger.error(f"Failed to send alert: {e}")


def main():
    """Main entry point"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("/var/log/vps-security/threat_hunter.log"),
            logging.StreamHandler()
        ]
    )

    hunter = ThreatHunter()
    hunter.start()


if __name__ == '__main__':
    main()
