"""
VPS System Hardening Module
Implements comprehensive security hardening for VPS servers
"""

import os
import subprocess
import logging
from pathlib import Path
from typing import List, Dict, Optional
import yaml

logger = logging.getLogger(__name__)


class VPSHardening:
    """Comprehensive VPS security hardening implementation"""

    def __init__(self, config_path: str = "/opt/vps-security-framework/config/main.yaml"):
        self.config = self._load_config(config_path)
        self.security_mode = self.config.get('security', {}).get('mode', 'aggressive')

    def _load_config(self, path: str) -> Dict:
        """Load configuration from YAML file"""
        try:
            with open(path, 'r') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            logger.warning(f"Config file not found: {path}")
            return {}

    def run_command(self, cmd: List[str], check=True) -> subprocess.CompletedProcess:
        """Execute shell command safely"""
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=check)
            logger.info(f"Command executed: {' '.join(cmd)}")
            return result
        except subprocess.CalledProcessError as e:
            logger.error(f"Command failed: {' '.join(cmd)}, Error: {e.stderr}")
            raise

    def harden_all(self):
        """Execute all hardening steps"""
        logger.info("Starting comprehensive VPS hardening...")

        steps = [
            ("Updating system packages", self.update_system),
            ("Configuring swap file", self.configure_swap),
            ("Hardening SSH", self.harden_ssh),
            ("Installing and configuring firewall", self.setup_firewall),
            ("Setting up Fail2Ban", self.setup_fail2ban),
            ("Configuring kernel parameters", self.harden_kernel),
            ("Setting up system auditing", self.setup_auditd),
            ("Disabling unnecessary services", self.disable_services),
            ("Hardening file permissions", self.harden_file_permissions),
            ("Setting up intrusion detection", self.setup_intrusion_detection),
        ]

        for description, func in steps:
            try:
                logger.info(f"Executing: {description}")
                func()
                logger.info(f"✓ Completed: {description}")
            except Exception as e:
                logger.error(f"✗ Failed: {description} - {str(e)}")
                if self.security_mode == "paranoid":
                    raise

        logger.info("VPS hardening completed successfully!")

    def update_system(self):
        """Update all system packages"""
        if os.path.exists("/usr/bin/dnf"):
            self.run_command(["dnf", "update", "-y"])
            self.run_command(["dnf", "upgrade", "-y"])
        elif os.path.exists("/usr/bin/apt"):
            self.run_command(["apt", "update", "-y"])
            self.run_command(["apt", "upgrade", "-y"])
            self.run_command(["apt", "dist-upgrade", "-y"])
            self.run_command(["apt", "autoremove", "-y"])

    def configure_swap(self):
        """Create and configure swap file"""
        swap_size_gb = self.config.get('system', {}).get('swap_size_gb', 4)
        swap_file = "/swapfile"

        # Check if swap exists
        result = self.run_command(["swapon", "--show"], check=False)
        if swap_file in result.stdout:
            logger.info("Swap file already configured")
            return

        # Create swap file
        swap_size_mb = swap_size_gb * 1024
        self.run_command(["fallocate", "-l", f"{swap_size_gb}G", swap_file])
        self.run_command(["chmod", "600", swap_file])
        self.run_command(["mkswap", swap_file])
        self.run_command(["swapon", swap_file])

        # Add to fstab
        fstab_entry = f"{swap_file} none swap sw 0 0\n"
        with open("/etc/fstab", "r") as f:
            if swap_file not in f.read():
                with open("/etc/fstab", "a") as f:
                    f.write(fstab_entry)

        # Configure swappiness
        self.run_command(["sysctl", "vm.swappiness=10"])
        with open("/etc/sysctl.d/99-swappiness.conf", "w") as f:
            f.write("vm.swappiness=10\n")

    def harden_ssh(self):
        """Harden SSH configuration"""
        ssh_config = "/etc/ssh/sshd_config"
        ssh_port = self.config.get('system', {}).get('ssh_port', 22)
        ssh_key_only = self.config.get('security', {}).get('ssh_key_only', True)

        # Backup original config
        self.run_command(["cp", ssh_config, f"{ssh_config}.bak"])

        # SSH hardening settings
        ssh_settings = {
            'Port': str(ssh_port),
            'Protocol': '2',
            'PermitRootLogin': 'prohibit-password' if ssh_key_only else 'yes',
            'PubkeyAuthentication': 'yes',
            'PasswordAuthentication': 'no' if ssh_key_only else 'yes',
            'PermitEmptyPasswords': 'no',
            'ChallengeResponseAuthentication': 'no',
            'UsePAM': 'yes',
            'X11Forwarding': 'no',
            'PrintMotd': 'no',
            'AcceptEnv': 'LANG LC_*',
            'Subsystem': 'sftp /usr/lib/openssh/sftp-server',
            'MaxAuthTries': '3',
            'MaxSessions': '2',
            'ClientAliveInterval': '300',
            'ClientAliveCountMax': '2',
            'LoginGraceTime': '60',
            'AllowUsers': '',  # Will be configured if IP whitelist exists
        }

        # Read existing config
        with open(ssh_config, 'r') as f:
            lines = f.readlines()

        # Update config
        new_lines = []
        updated_keys = set()

        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            key = line.split()[0] if line.split() else ''
            if key in ssh_settings and key not in updated_keys:
                new_lines.append(f"{key} {ssh_settings[key]}\n")
                updated_keys.add(key)
            else:
                new_lines.append(line + "\n")

        # Add missing settings
        for key, value in ssh_settings.items():
            if key not in updated_keys and value:
                new_lines.append(f"{key} {value}\n")

        # Write updated config
        with open(ssh_config, 'w') as f:
            f.writelines(new_lines)

        # Restart SSH
        self.run_command(["systemctl", "restart", "sshd"])

    def setup_firewall(self):
        """Setup and configure CSF firewall"""
        # Install CSF
        if not os.path.exists("/etc/csf"):
            self.run_command(["wget", "-O", "/tmp/csf.tgz",
                            "https://download.configserver.com/csf.tgz"])
            self.run_command(["tar", "-xzf", "/tmp/csf.tgz", "-C", "/tmp"])
            original_dir = os.getcwd()
            os.chdir("/tmp/csf")
            self.run_command(["sh", "install.sh"])
            os.chdir(original_dir)

        # Configure CSF
        csf_conf = "/etc/csf/csf.conf"

        # Basic CSF configuration
        csf_settings = {
            'TESTING': '0',  # Disable testing mode
            'TCP_IN': '22,25,53,80,443,2082,2083,2086,2087,2095,2096',
            'TCP_OUT': '1:65535',
            'UDP_IN': '53',
            'UDP_OUT': '1:65535',
            'DENY_IP_LIMIT': '200',
            'DENY_TEMP_IP_LIMIT': '100',
            'LF_SSHD': '5',  # SSH login failures
            'LF_FTPD': '10',
            'LF_SMTPAUTH': '5',
            'LF_CPANEL': '5',
            'LF_MODSEC': '5',
            'CT_LIMIT': '100',  # Connection limit
            'PORTFLOOD': '22;tcp;5;300',  # Port flood protection
            'SYNFLOOD': '1',
            'SYNFLOOD_RATE': '100/s',
            'SYNFLOOD_BURST': '150',
        }

        # Update CSF config
        with open(csf_conf, 'r') as f:
            content = f.read()

        for key, value in csf_settings.items():
            content = self._update_config_value(content, key, value)

        with open(csf_conf, 'w') as f:
            f.write(content)

        # Restart CSF
        self.run_command(["csf", "-r"])
        self.run_command(["systemctl", "enable", "csf"])
        self.run_command(["systemctl", "enable", "lfd"])

    def setup_fail2ban(self):
        """Configure Fail2Ban with custom jails"""
        # Create custom jail configuration
        jail_local = "/etc/fail2ban/jail.local"

        jail_config = """
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5
destemail = {admin_email}
sendername = Fail2Ban
action = %(action_mwl)s

[sshd]
enabled = true
port = {ssh_port}
logpath = /var/log/auth.log
maxretry = 3

[sshd-ddos]
enabled = true
port = {ssh_port}
logpath = /var/log/auth.log

[recidive]
enabled = true
bantime = 604800
findtime = 86400
maxretry = 5

[cpanel]
enabled = true
port = 2082,2083,2086,2087,2095,2096
logpath = /usr/local/cpanel/logs/login_log
maxretry = 5

[exim]
enabled = true
port = 25,465,587
logpath = /var/log/exim_mainlog

[postfix]
enabled = true
port = smtp,ssmtp
logpath = /var/log/mail.log

[apache-auth]
enabled = true
port = http,https
logpath = /var/log/apache*/*error.log

[apache-badbots]
enabled = true
port = http,https
logpath = /var/log/apache*/*access.log

[apache-noscript]
enabled = true
port = http,https
logpath = /var/log/apache*/*error.log

[apache-overflows]
enabled = true
port = http,https
logpath = /var/log/apache*/*error.log

[php-url-fopen]
enabled = true
port = http,https
logpath = /var/log/apache*/*access.log
""".format(
            admin_email=self.config.get('system', {}).get('admin_email', 'admin@localhost'),
            ssh_port=self.config.get('system', {}).get('ssh_port', 22)
        )

        with open(jail_local, 'w') as f:
            f.write(jail_config)

        # Restart Fail2Ban
        self.run_command(["systemctl", "enable", "fail2ban"])
        self.run_command(["systemctl", "restart", "fail2ban"])

    def harden_kernel(self):
        """Apply kernel security hardening parameters"""
        sysctl_conf = "/etc/sysctl.d/99-security-hardening.conf"

        kernel_params = """
# IP Forwarding
net.ipv4.ip_forward = 0
net.ipv6.conf.all.forwarding = 0

# SYN Cookies
net.ipv4.tcp_syncookies = 1
net.ipv4.tcp_syn_retries = 2
net.ipv4.tcp_synack_retries = 2
net.ipv4.tcp_max_syn_backlog = 4096

# Ignore ICMP redirects
net.ipv4.conf.all.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv6.conf.default.accept_redirects = 0

# Ignore source packet routing
net.ipv4.conf.all.accept_source_route = 0
net.ipv6.conf.all.accept_source_route = 0
net.ipv4.conf.default.accept_source_route = 0
net.ipv6.conf.default.accept_source_route = 0

# Ignore send redirects
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.default.send_redirects = 0

# Disable source packet routing
net.ipv4.conf.all.accept_source_route = 0
net.ipv6.conf.all.accept_source_route = 0

# Log Martians
net.ipv4.conf.all.log_martians = 1
net.ipv4.icmp_ignore_bogus_error_responses = 1

# Ignore ICMP ping requests
net.ipv4.icmp_echo_ignore_all = 0

# Ignore Directed pings
net.ipv4.icmp_echo_ignore_broadcasts = 1

# Enable ExecShield
kernel.exec-shield = 1
kernel.randomize_va_space = 2

# Controls the System Request debugging functionality
kernel.sysrq = 0

# Controls whether core dumps will append PID to filename
kernel.core_uses_pid = 1

# Restrict dmesg access
kernel.dmesg_restrict = 1

# Restrict access to kernel pointers
kernel.kptr_restrict = 2

# Restrict kernel logs
kernel.printk = 3 3 3 3

# Protect against time-wait assassination
net.ipv4.tcp_rfc1337 = 1

# Memory protection
kernel.yama.ptrace_scope = 1

# File system hardening
fs.suid_dumpable = 0
fs.protected_hardlinks = 1
fs.protected_symlinks = 1
"""

        with open(sysctl_conf, 'w') as f:
            f.write(kernel_params)

        # Apply settings
        self.run_command(["sysctl", "-p", sysctl_conf])

    def setup_auditd(self):
        """Configure system auditing with auditd"""
        if not os.path.exists("/sbin/auditd"):
            # Install auditd
            if os.path.exists("/usr/bin/dnf"):
                self.run_command(["dnf", "install", "-y", "audit"])
            else:
                self.run_command(["apt", "install", "-y", "auditd"])

        # Custom audit rules
        audit_rules = "/etc/audit/rules.d/security.rules"

        rules_content = """
# Delete all existing rules
-D

# Buffer Size
-b 8192

# Failure Mode
-f 1

# Audit system calls
-a always,exit -F arch=b64 -S adjtimex -S settimeofday -k time-change
-a always,exit -F arch=b32 -S adjtimex -S settimeofday -S stime -k time-change
-a always,exit -F arch=b64 -S clock_settime -k time-change
-a always,exit -F arch=b32 -S clock_settime -k time-change
-w /etc/localtime -p wa -k time-change

# Audit user/group modifications
-w /etc/group -p wa -k identity
-w /etc/passwd -p wa -k identity
-w /etc/gshadow -p wa -k identity
-w /etc/shadow -p wa -k identity
-w /etc/security/opasswd -p wa -k identity

# Audit network
-a always,exit -F arch=b64 -S sethostname -S setdomainname -k system-locale
-a always,exit -F arch=b32 -S sethostname -S setdomainname -k system-locale
-w /etc/issue -p wa -k system-locale
-w /etc/issue.net -p wa -k system-locale
-w /etc/hosts -p wa -k system-locale
-w /etc/network -p wa -k system-locale

# Audit SELinux events
-w /etc/selinux/ -p wa -k MAC-policy

# Audit login/logout events
-w /var/log/faillog -p wa -k logins
-w /var/log/lastlog -p wa -k logins
-w /var/log/tallylog -p wa -k logins

# Audit session initiation
-w /var/run/utmp -p wa -k session
-w /var/log/wtmp -p wa -k session
-w /var/log/btmp -p wa -k session

# Audit permission modifications
-a always,exit -F arch=b64 -S chmod -S fchmod -S fchmodat -F auid>=1000 -F auid!=4294967295 -k perm_mod
-a always,exit -F arch=b32 -S chmod -S fchmod -S fchmodat -F auid>=1000 -F auid!=4294967295 -k perm_mod
-a always,exit -F arch=b64 -S chown -S fchown -S fchownat -S lchown -F auid>=1000 -F auid!=4294967295 -k perm_mod
-a always,exit -F arch=b32 -S chown -S fchown -S fchownat -S lchown -F auid>=1000 -F auid!=4294967295 -k perm_mod

# Audit unsuccessful file access
-a always,exit -F arch=b64 -S open -S openat -F exit=-EACCES -F auid>=1000 -F auid!=4294967295 -k access
-a always,exit -F arch=b32 -S open -S openat -F exit=-EACCES -F auid>=1000 -F auid!=4294967295 -k access
-a always,exit -F arch=b64 -S open -S openat -F exit=-EPERM -F auid>=1000 -F auid!=4294967295 -k access
-a always,exit -F arch=b32 -S open -S openat -F exit=-EPERM -F auid>=1000 -F auid!=4294967295 -k access

# Audit privileged commands
-a always,exit -F path=/usr/bin/sudo -F perm=x -F auid>=1000 -F auid!=4294967295 -k privileged

# Audit file deletion
-a always,exit -F arch=b64 -S unlink -S unlinkat -S rename -S renameat -F auid>=1000 -F auid!=4294967295 -k delete
-a always,exit -F arch=b32 -S unlink -S unlinkat -S rename -S renameat -F auid>=1000 -F auid!=4294967295 -k delete

# Make configuration immutable
-e 2
"""

        with open(audit_rules, 'w') as f:
            f.write(rules_content)

        # Restart auditd
        self.run_command(["systemctl", "enable", "auditd"])
        self.run_command(["service", "auditd", "restart"])

    def disable_services(self):
        """Disable unnecessary services"""
        unnecessary_services = [
            'avahi-daemon',
            'cups',
            'isc-dhcp-server',
            'isc-dhcp-server6',
            'nfs-server',
            'rpcbind',
            'rsync',
            'snmpd',
        ]

        for service in unnecessary_services:
            try:
                self.run_command(["systemctl", "stop", service], check=False)
                self.run_command(["systemctl", "disable", service], check=False)
            except:
                pass  # Service might not exist

    def harden_file_permissions(self):
        """Harden critical file permissions"""
        file_permissions = {
            '/etc/passwd': '0644',
            '/etc/shadow': '0000',
            '/etc/group': '0644',
            '/etc/gshadow': '0000',
            '/etc/ssh/sshd_config': '0600',
            '/boot/grub2/grub.cfg': '0600',
            '/etc/crontab': '0600',
        }

        for file_path, perms in file_permissions.items():
            if os.path.exists(file_path):
                self.run_command(["chmod", perms, file_path])

    def setup_intrusion_detection(self):
        """Setup basic intrusion detection"""
        # Install and configure AIDE (Advanced Intrusion Detection Environment)
        if os.path.exists("/usr/bin/dnf"):
            self.run_command(["dnf", "install", "-y", "aide"])
        else:
            self.run_command(["apt", "install", "-y", "aide"])

        # Initialize AIDE database
        if not os.path.exists("/var/lib/aide/aide.db"):
            self.run_command(["aide", "--init"])
            self.run_command(["cp", "/var/lib/aide/aide.db.new", "/var/lib/aide/aide.db"])

        # Create cron job for daily checks
        cron_job = "0 5 * * * /usr/sbin/aide --check\n"
        cron_file = "/etc/cron.d/aide"
        with open(cron_file, 'w') as f:
            f.write(cron_job)

    @staticmethod
    def _update_config_value(content: str, key: str, value: str) -> str:
        """Update configuration file value"""
        lines = content.split('\n')
        updated = False
        new_lines = []

        for line in lines:
            if line.strip().startswith(f"{key} =") or line.strip().startswith(f'{key}='):
                new_lines.append(f'{key} = "{value}"')
                updated = True
            else:
                new_lines.append(line)

        if not updated:
            new_lines.append(f'{key} = "{value}"')

        return '\n'.join(new_lines)


def main():
    """Main entry point for VPS hardening"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    hardener = VPSHardening()
    hardener.harden_all()


if __name__ == '__main__':
    main()
