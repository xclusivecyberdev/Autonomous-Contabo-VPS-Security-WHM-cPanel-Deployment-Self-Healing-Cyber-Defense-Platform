#!/usr/bin/env python3

"""
Autonomous VPS Security Framework - Interactive Setup Wizard
Version: 1.0.0

This wizard guides administrators through the initial configuration of the
VPS security framework, collecting all necessary information for deployment.
"""

import os
import sys
import re
import yaml
import argparse
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional
from getpass import getpass

try:
    from rich.console import Console
    from rich.prompt import Prompt, Confirm
    from rich.panel import Panel
    from rich.table import Table
    from rich import print as rprint
except ImportError:
    print("Installing required dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "rich"])
    from rich.console import Console
    from rich.prompt import Prompt, Confirm
    from rich.panel import Panel
    from rich.table import Table
    from rich import print as rprint

console = Console()


class SetupWizard:
    """Interactive setup wizard for VPS security framework"""

    def __init__(self, non_interactive: bool = False, config_data: Optional[Dict] = None):
        self.non_interactive = non_interactive
        self.config_data = config_data or {}
        self.config_path = Path("/opt/vps-security-framework/config/main.yaml")
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

    def display_welcome(self):
        """Display welcome banner"""
        console.clear()
        welcome_text = """
[bold cyan]═══════════════════════════════════════════════════════════════════[/bold cyan]
[bold green]  VPS Security Framework - Interactive Setup Wizard[/bold green]
[bold cyan]═══════════════════════════════════════════════════════════════════[/bold cyan]

Welcome to the Autonomous VPS Security & WHM/cPanel Deployment Framework!

This wizard will guide you through the initial configuration process.
Please answer the following questions to customize your installation.

[yellow]Press Enter to continue...[/yellow]
        """
        console.print(Panel(welcome_text, border_style="blue"))
        if not self.non_interactive:
            input()

    def validate_ip(self, ip: str) -> bool:
        """Validate IP address format"""
        pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        if re.match(pattern, ip):
            parts = ip.split('.')
            return all(0 <= int(part) <= 255 for part in parts)
        return False

    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))

    def validate_hostname(self, hostname: str) -> bool:
        """Validate hostname format"""
        pattern = r'^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$'
        return bool(re.match(pattern, hostname))

    def get_system_info(self):
        """Gather system information"""
        console.print("\n[bold cyan]System Information[/bold cyan]")
        console.print("─" * 70)

        # VPS IP Address
        while True:
            vps_ip = self.config_data.get('vps_ip') or Prompt.ask(
                "[green]VPS IP Address[/green]",
                default=self._detect_public_ip()
            )
            if self.validate_ip(vps_ip):
                self.config_data['vps_ip'] = vps_ip
                break
            console.print("[red]Invalid IP address. Please try again.[/red]")

        # SSH Port
        ssh_port = self.config_data.get('ssh_port') or Prompt.ask(
            "[green]SSH Port[/green]",
            default="22"
        )
        self.config_data['ssh_port'] = int(ssh_port)

        # Hostname
        while True:
            hostname = self.config_data.get('hostname') or Prompt.ask(
                "[green]Server Hostname (FQDN)[/green]",
                default=f"server.{self._get_domain_from_ip(vps_ip)}"
            )
            if self.validate_hostname(hostname):
                self.config_data['hostname'] = hostname
                break
            console.print("[red]Invalid hostname format. Example: server.example.com[/red]")

        # Swap size
        swap_size = self.config_data.get('swap_size_gb') or Prompt.ask(
            "[green]Swap file size (GB)[/green]",
            default="4"
        )
        self.config_data['swap_size_gb'] = int(swap_size)

        # Timezone
        timezone = self.config_data.get('timezone') or Prompt.ask(
            "[green]Timezone[/green]",
            default="UTC"
        )
        self.config_data['timezone'] = timezone

    def get_security_config(self):
        """Gather security configuration"""
        console.print("\n[bold cyan]Security Configuration[/bold cyan]")
        console.print("─" * 70)

        # Security mode
        console.print("\n[yellow]Security Modes:[/yellow]")
        console.print("  [green]standard[/green]   - Balanced security and performance")
        console.print("  [green]aggressive[/green] - High security, more restrictive")
        console.print("  [green]paranoid[/green]   - Maximum security, may impact usability")

        security_mode = self.config_data.get('security_mode') or Prompt.ask(
            "\n[green]Security Mode[/green]",
            choices=["standard", "aggressive", "paranoid"],
            default="aggressive"
        )
        self.config_data['security_mode'] = security_mode

        # Auto-patching
        auto_patching = self.config_data.get('auto_patching')
        if auto_patching is None:
            auto_patching = Confirm.ask(
                "[green]Enable automatic security patching?[/green]",
                default=True
            )
        self.config_data['auto_patching'] = auto_patching

        # Auto-blocking
        auto_blocking = self.config_data.get('auto_blocking')
        if auto_blocking is None:
            auto_blocking = Confirm.ask(
                "[green]Enable automatic IP blocking for threats?[/green]",
                default=True
            )
        self.config_data['auto_blocking'] = auto_blocking

        # Self-healing
        self_healing = self.config_data.get('self_healing')
        if self_healing is None:
            self_healing = Confirm.ask(
                "[green]Enable self-healing capabilities?[/green]",
                default=True
            )
        self.config_data['self_healing'] = self_healing

        # SSH Key authentication
        ssh_key_only = self.config_data.get('ssh_key_only')
        if ssh_key_only is None:
            ssh_key_only = Confirm.ask(
                "[green]Disable SSH password authentication (key-only)?[/green]",
                default=True
            )
        self.config_data['ssh_key_only'] = ssh_key_only

        # Admin IP whitelist
        console.print("\n[yellow]Enter allowed IP addresses for SSH access (one per line, empty to finish):[/yellow]")
        allowed_ips = self.config_data.get('ssh_allowed_ips', [])
        if not allowed_ips and not self.non_interactive:
            while True:
                ip = Prompt.ask("[green]Allowed IP (or press Enter to finish)[/green]", default="")
                if not ip:
                    break
                if self.validate_ip(ip) or '/' in ip:  # Allow CIDR notation
                    allowed_ips.append(ip)
                else:
                    console.print("[red]Invalid IP address format[/red]")
        self.config_data['ssh_allowed_ips'] = allowed_ips

    def get_admin_config(self):
        """Gather admin configuration"""
        console.print("\n[bold cyan]Administrator Configuration[/bold cyan]")
        console.print("─" * 70)

        # Admin email
        while True:
            admin_email = self.config_data.get('admin_email') or Prompt.ask(
                "[green]Admin Email Address[/green]"
            )
            if self.validate_email(admin_email):
                self.config_data['admin_email'] = admin_email
                break
            console.print("[red]Invalid email format[/red]")

        # Admin password
        if not self.config_data.get('admin_password') and not self.non_interactive:
            while True:
                password = getpass("[green]Dashboard Admin Password: [/green]")
                password_confirm = getpass("[green]Confirm Password: [/green]")
                if password == password_confirm:
                    if len(password) >= 12:
                        self.config_data['admin_password'] = password
                        break
                    else:
                        console.print("[red]Password must be at least 12 characters[/red]")
                else:
                    console.print("[red]Passwords do not match[/red]")

    def get_whm_cpanel_config(self):
        """Gather WHM/cPanel configuration"""
        console.print("\n[bold cyan]WHM/cPanel Configuration[/bold cyan]")
        console.print("─" * 70)

        # Enable WHM/cPanel
        enable_cpanel = self.config_data.get('enable_cpanel')
        if enable_cpanel is None:
            enable_cpanel = Confirm.ask(
                "[green]Install WHM/cPanel?[/green]",
                default=True
            )
        self.config_data['enable_cpanel'] = enable_cpanel

        if enable_cpanel:
            # cPanel version
            cpanel_version = self.config_data.get('cpanel_version') or Prompt.ask(
                "[green]cPanel Version[/green]",
                default="latest"
            )
            self.config_data['cpanel_version'] = cpanel_version

            # MySQL version
            mysql_version = self.config_data.get('mysql_version') or Prompt.ask(
                "[green]MySQL/MariaDB Version[/green]",
                choices=["10.6", "10.11", "8.0"],
                default="10.6"
            )
            self.config_data['mysql_version'] = mysql_version

            # PHP versions
            console.print("\n[yellow]Select PHP versions to install (comma-separated):[/yellow]")
            console.print("  Available: 7.4, 8.0, 8.1, 8.2, 8.3")
            php_versions = self.config_data.get('php_versions') or Prompt.ask(
                "[green]PHP Versions[/green]",
                default="7.4,8.1,8.2"
            )
            if isinstance(php_versions, str):
                self.config_data['php_versions'] = [v.strip() for v in php_versions.split(',')]
            else:
                self.config_data['php_versions'] = php_versions

            # Nameservers
            ns1 = self.config_data.get('nameserver1') or Prompt.ask(
                "[green]Primary Nameserver[/green]",
                default=f"ns1.{self.config_data['hostname']}"
            )
            self.config_data['nameserver1'] = ns1

            ns2 = self.config_data.get('nameserver2') or Prompt.ask(
                "[green]Secondary Nameserver[/green]",
                default=f"ns2.{self.config_data['hostname']}"
            )
            self.config_data['nameserver2'] = ns2

    def get_cloudflare_config(self):
        """Gather Cloudflare configuration"""
        console.print("\n[bold cyan]Cloudflare Integration[/bold cyan]")
        console.print("─" * 70)

        enable_cloudflare = self.config_data.get('enable_cloudflare')
        if enable_cloudflare is None:
            enable_cloudflare = Confirm.ask(
                "[green]Enable Cloudflare integration?[/green]",
                default=False
            )
        self.config_data['enable_cloudflare'] = enable_cloudflare

        if enable_cloudflare:
            cf_api_token = self.config_data.get('cloudflare_api_token') or Prompt.ask(
                "[green]Cloudflare API Token[/green]"
            )
            self.config_data['cloudflare_api_token'] = cf_api_token

            cf_zone_id = self.config_data.get('cloudflare_zone_id') or Prompt.ask(
                "[green]Cloudflare Zone ID (optional)[/green]",
                default=""
            )
            if cf_zone_id:
                self.config_data['cloudflare_zone_id'] = cf_zone_id

            cf_proxy = self.config_data.get('cloudflare_proxy')
            if cf_proxy is None:
                cf_proxy = Confirm.ask(
                    "[green]Enable Cloudflare proxy for DNS records?[/green]",
                    default=True
                )
            self.config_data['cloudflare_proxy'] = cf_proxy

    def get_threat_intel_config(self):
        """Gather threat intelligence API configuration"""
        console.print("\n[bold cyan]Threat Intelligence APIs[/bold cyan]")
        console.print("─" * 70)

        console.print("\n[yellow]These API keys are optional but recommended for enhanced threat detection.[/yellow]\n")

        # VirusTotal
        vt_key = self.config_data.get('virustotal_api_key') or Prompt.ask(
            "[green]VirusTotal API Key (optional)[/green]",
            default=""
        )
        if vt_key:
            self.config_data['virustotal_api_key'] = vt_key

        # AbuseIPDB
        abuse_key = self.config_data.get('abuseipdb_api_key') or Prompt.ask(
            "[green]AbuseIPDB API Key (optional)[/green]",
            default=""
        )
        if abuse_key:
            self.config_data['abuseipdb_api_key'] = abuse_key

        # Shodan
        shodan_key = self.config_data.get('shodan_api_key') or Prompt.ask(
            "[green]Shodan API Key (optional)[/green]",
            default=""
        )
        if shodan_key:
            self.config_data['shodan_api_key'] = shodan_key

    def get_monitoring_config(self):
        """Gather monitoring configuration"""
        console.print("\n[bold cyan]Monitoring & Alerts[/bold cyan]")
        console.print("─" * 70)

        # Log retention
        log_retention = self.config_data.get('log_retention_days') or Prompt.ask(
            "[green]Log retention period (days)[/green]",
            default="90"
        )
        self.config_data['log_retention_days'] = int(log_retention)

        # Metric retention
        metric_retention = self.config_data.get('metric_retention_days') or Prompt.ask(
            "[green]Metric retention period (days)[/green]",
            default="365"
        )
        self.config_data['metric_retention_days'] = int(metric_retention)

        # Alert thresholds
        cpu_threshold = self.config_data.get('cpu_alert_threshold') or Prompt.ask(
            "[green]CPU usage alert threshold (%)[/green]",
            default="80"
        )
        self.config_data['cpu_alert_threshold'] = int(cpu_threshold)

        memory_threshold = self.config_data.get('memory_alert_threshold') or Prompt.ask(
            "[green]Memory usage alert threshold (%)[/green]",
            default="85"
        )
        self.config_data['memory_alert_threshold'] = int(memory_threshold)

        disk_threshold = self.config_data.get('disk_alert_threshold') or Prompt.ask(
            "[green]Disk usage alert threshold (%)[/green]",
            default="90"
        )
        self.config_data['disk_alert_threshold'] = int(disk_threshold)

    def display_summary(self):
        """Display configuration summary"""
        console.print("\n[bold cyan]Configuration Summary[/bold cyan]")
        console.print("═" * 70)

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Setting", style="cyan", width=30)
        table.add_column("Value", style="green")

        # System
        table.add_row("VPS IP", self.config_data.get('vps_ip', 'N/A'))
        table.add_row("Hostname", self.config_data.get('hostname', 'N/A'))
        table.add_row("SSH Port", str(self.config_data.get('ssh_port', 22)))

        # Security
        table.add_row("Security Mode", self.config_data.get('security_mode', 'standard'))
        table.add_row("Auto-Patching", "Enabled" if self.config_data.get('auto_patching') else "Disabled")
        table.add_row("Self-Healing", "Enabled" if self.config_data.get('self_healing') else "Disabled")

        # WHM/cPanel
        if self.config_data.get('enable_cpanel'):
            table.add_row("WHM/cPanel", "Enabled")
            table.add_row("PHP Versions", ", ".join(self.config_data.get('php_versions', [])))

        # Cloudflare
        table.add_row("Cloudflare", "Enabled" if self.config_data.get('enable_cloudflare') else "Disabled")

        # Admin
        table.add_row("Admin Email", self.config_data.get('admin_email', 'N/A'))

        console.print(table)

    def save_configuration(self):
        """Save configuration to YAML file"""
        config = {
            'system': {
                'vps_ip': self.config_data.get('vps_ip'),
                'hostname': self.config_data.get('hostname'),
                'ssh_port': self.config_data.get('ssh_port', 22),
                'swap_size_gb': self.config_data.get('swap_size_gb', 4),
                'timezone': self.config_data.get('timezone', 'UTC'),
                'admin_email': self.config_data.get('admin_email'),
            },
            'security': {
                'mode': self.config_data.get('security_mode', 'aggressive'),
                'auto_patching': self.config_data.get('auto_patching', True),
                'auto_blocking': self.config_data.get('auto_blocking', True),
                'self_healing': self.config_data.get('self_healing', True),
                'ssh_key_only': self.config_data.get('ssh_key_only', True),
                'ssh_allowed_ips': self.config_data.get('ssh_allowed_ips', []),
            },
            'whm_cpanel': {
                'enabled': self.config_data.get('enable_cpanel', False),
                'version': self.config_data.get('cpanel_version', 'latest'),
                'mysql_version': self.config_data.get('mysql_version', '10.6'),
                'php_versions': self.config_data.get('php_versions', ['8.1', '8.2']),
                'nameserver1': self.config_data.get('nameserver1'),
                'nameserver2': self.config_data.get('nameserver2'),
            },
            'cloudflare': {
                'enabled': self.config_data.get('enable_cloudflare', False),
                'api_token': self.config_data.get('cloudflare_api_token', ''),
                'zone_id': self.config_data.get('cloudflare_zone_id', ''),
                'proxy_enabled': self.config_data.get('cloudflare_proxy', True),
            },
            'threat_intelligence': {
                'virustotal_api_key': self.config_data.get('virustotal_api_key', ''),
                'abuseipdb_api_key': self.config_data.get('abuseipdb_api_key', ''),
                'shodan_api_key': self.config_data.get('shodan_api_key', ''),
            },
            'monitoring': {
                'log_retention_days': self.config_data.get('log_retention_days', 90),
                'metric_retention_days': self.config_data.get('metric_retention_days', 365),
                'alert_thresholds': {
                    'cpu_percent': self.config_data.get('cpu_alert_threshold', 80),
                    'memory_percent': self.config_data.get('memory_alert_threshold', 85),
                    'disk_percent': self.config_data.get('disk_alert_threshold', 90),
                },
            },
        }

        with open(self.config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        console.print(f"\n[green]✓ Configuration saved to {self.config_path}[/green]")

        # Save admin password separately (encrypted in production)
        if self.config_data.get('admin_password'):
            password_file = Path("/opt/vps-security-framework/config/.admin_password")
            password_file.write_text(self.config_data['admin_password'])
            os.chmod(password_file, 0o600)

    def run(self):
        """Run the complete setup wizard"""
        try:
            if not self.non_interactive:
                self.display_welcome()

            self.get_system_info()
            self.get_security_config()
            self.get_admin_config()
            self.get_whm_cpanel_config()
            self.get_cloudflare_config()
            self.get_threat_intel_config()
            self.get_monitoring_config()

            self.display_summary()

            if not self.non_interactive:
                if not Confirm.ask("\n[yellow]Proceed with this configuration?[/yellow]", default=True):
                    console.print("[red]Setup cancelled by user.[/red]")
                    sys.exit(0)

            self.save_configuration()

            console.print("\n[bold green]✓ Setup wizard completed successfully![/bold green]")
            console.print("\n[cyan]Next steps:[/cyan]")
            console.print("  1. The main installation will continue automatically")
            console.print("  2. Review your configuration at /opt/vps-security-framework/config/main.yaml")
            console.print("  3. Access the dashboard after installation completes\n")

        except KeyboardInterrupt:
            console.print("\n\n[yellow]Setup interrupted by user.[/yellow]")
            sys.exit(1)
        except Exception as e:
            console.print(f"\n[red]Error during setup: {e}[/red]")
            raise

    @staticmethod
    def _detect_public_ip() -> str:
        """Detect public IP address"""
        try:
            import urllib.request
            return urllib.request.urlopen('https://api.ipify.org').read().decode('utf8')
        except:
            return "0.0.0.0"

    @staticmethod
    def _get_domain_from_ip(ip: str) -> str:
        """Get domain from IP (placeholder)"""
        return "example.com"


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='VPS Security Framework Setup Wizard')
    parser.add_argument('--non-interactive', action='store_true', help='Run in non-interactive mode')
    parser.add_argument('--vps-ip', help='VPS IP address')
    parser.add_argument('--hostname', help='Server hostname')
    parser.add_argument('--admin-email', help='Admin email address')
    parser.add_argument('--enable-cpanel', choices=['yes', 'no'], help='Enable WHM/cPanel')
    parser.add_argument('--enable-cloudflare', choices=['yes', 'no'], help='Enable Cloudflare')
    parser.add_argument('--security-mode', choices=['standard', 'aggressive', 'paranoid'], help='Security mode')

    args = parser.parse_args()

    config_data = {}
    if args.non_interactive:
        config_data = {
            'vps_ip': args.vps_ip,
            'hostname': args.hostname,
            'admin_email': args.admin_email,
            'enable_cpanel': args.enable_cpanel == 'yes' if args.enable_cpanel else False,
            'enable_cloudflare': args.enable_cloudflare == 'yes' if args.enable_cloudflare else False,
            'security_mode': args.security_mode or 'aggressive',
        }

    wizard = SetupWizard(non_interactive=args.non_interactive, config_data=config_data)
    wizard.run()


if __name__ == '__main__':
    main()
