"""
WHM/cPanel Automated Installation Module
Handles complete silent installation and configuration of WHM/cPanel
"""

import os
import subprocess
import logging
import time
import yaml
import requests
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class WHMcPanelInstaller:
    """Automated WHM/cPanel installation and configuration"""

    def __init__(self, config_path: str = "/opt/vps-security-framework/config/main.yaml"):
        self.config = self._load_config(config_path)
        self.cpanel_config = self.config.get('whm_cpanel', {})
        self.system_config = self.config.get('system', {})

    def _load_config(self, path: str) -> Dict:
        """Load configuration"""
        try:
            with open(path, 'r') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            logger.warning(f"Config file not found: {path}")
            return {}

    def run_command(self, cmd: str, shell=True) -> subprocess.CompletedProcess:
        """Execute shell command"""
        try:
            result = subprocess.run(
                cmd,
                shell=shell,
                capture_output=True,
                text=True,
                check=True
            )
            logger.info(f"Command executed: {cmd}")
            return result
        except subprocess.CalledProcessError as e:
            logger.error(f"Command failed: {cmd}, Error: {e.stderr}")
            raise

    def install_all(self):
        """Execute complete WHM/cPanel installation"""
        if not self.cpanel_config.get('enabled', False):
            logger.info("WHM/cPanel installation disabled in configuration")
            return

        logger.info("Starting WHM/cPanel installation...")

        steps = [
            ("Checking system requirements", self.check_requirements),
            ("Configuring hostname", self.configure_hostname),
            ("Installing WHM/cPanel", self.install_cpanel),
            ("Configuring MySQL/MariaDB", self.configure_mysql),
            ("Installing PHP versions", self.install_php_versions),
            ("Configuring nameservers", self.configure_nameservers),
            ("Hardening Exim mail server", self.harden_exim),
            ("Configuring Apache/LiteSpeed", self.configure_webserver),
            ("Setting up WHM API", self.setup_api),
            ("Applying security patches", self.apply_security_patches),
        ]

        for description, func in steps:
            try:
                logger.info(f"Executing: {description}")
                func()
                logger.info(f"✓ Completed: {description}")
            except Exception as e:
                logger.error(f"✗ Failed: {description} - {str(e)}")
                raise

        logger.info("WHM/cPanel installation completed successfully!")

    def check_requirements(self):
        """Verify system meets cPanel requirements"""
        # Check OS
        result = self.run_command("cat /etc/os-release")
        if not any(os_name in result.stdout.lower() for os_name in ['almalinux', 'rocky', 'centos', 'cloudlinux']):
            raise RuntimeError("Unsupported OS for cPanel. Use AlmaLinux, Rocky Linux, or CentOS.")

        # Check if cPanel is already installed
        if os.path.exists("/usr/local/cpanel"):
            logger.info("cPanel is already installed")
            return

        # Check disk space (minimum 20GB)
        result = self.run_command("df -BG / | awk 'NR==2 {print $4}' | sed 's/G//'")
        disk_space = int(result.stdout.strip())
        if disk_space < 20:
            raise RuntimeError(f"Insufficient disk space. Required: 20GB, Available: {disk_space}GB")

        # Check RAM (minimum 1GB, recommended 2GB)
        result = self.run_command("free -g | awk 'NR==2 {print $2}'")
        ram_gb = int(result.stdout.strip())
        if ram_gb < 1:
            raise RuntimeError("Insufficient RAM. Minimum 1GB required.")

        logger.info("System requirements check passed")

    def configure_hostname(self):
        """Configure system hostname and FQDN"""
        hostname = self.system_config.get('hostname', 'server.example.com')

        # Set hostname
        self.run_command(f"hostnamectl set-hostname {hostname}")

        # Update /etc/hosts
        vps_ip = self.system_config.get('vps_ip', '0.0.0.0')
        hosts_entry = f"{vps_ip} {hostname} {hostname.split('.')[0]}\n"

        with open("/etc/hosts", "r") as f:
            hosts_content = f.read()

        if hostname not in hosts_content:
            with open("/etc/hosts", "a") as f:
                f.write(hosts_entry)

        logger.info(f"Hostname configured: {hostname}")

    def install_cpanel(self):
        """Install WHM/cPanel"""
        if os.path.exists("/usr/local/cpanel/cpanel"):
            logger.info("cPanel already installed, skipping installation")
            return

        # Download and run installer
        logger.info("Downloading cPanel installer (this may take several hours)...")

        installer_cmd = """
        cd /home
        curl -o latest -L https://securedownloads.cpanel.net/latest
        sh latest
        """

        # Run installer (this can take 1-3 hours)
        self.run_command(installer_cmd)

        # Verify installation
        if not os.path.exists("/usr/local/cpanel/cpanel"):
            raise RuntimeError("cPanel installation failed")

        logger.info("cPanel installation completed")

    def configure_mysql(self):
        """Configure MySQL/MariaDB"""
        mysql_version = self.cpanel_config.get('mysql_version', '10.6')

        # Set MySQL profile
        if '10.' in mysql_version:
            # MariaDB
            self.run_command(f"/usr/local/cpanel/bin/whmapi1 start_background_mysql_upgrade version={mysql_version}")

        # Secure MySQL installation
        mysql_secure_script = """
        /usr/bin/mysql_secure_installation <<EOF

        y
        $(openssl rand -base64 32)
        $(openssl rand -base64 32)
        y
        y
        y
        y
        EOF
        """

        try:
            self.run_command(mysql_secure_script)
        except:
            logger.warning("MySQL secure installation may have partially failed")

        # Optimize MySQL configuration
        mysql_config = """
[mysqld]
max_connections = 250
key_buffer_size = 256M
max_allowed_packet = 64M
thread_stack = 256K
thread_cache_size = 8
query_cache_size = 64M
query_cache_limit = 2M
innodb_buffer_pool_size = 512M
innodb_log_file_size = 128M
innodb_log_buffer_size = 8M
innodb_flush_log_at_trx_commit = 2
innodb_lock_wait_timeout = 50

[mysqldump]
quick
quote-names
max_allowed_packet = 64M
"""

        with open("/etc/my.cnf.d/cpanel.cnf", "w") as f:
            f.write(mysql_config)

        # Restart MySQL
        self.run_command("systemctl restart mysql")

        logger.info("MySQL/MariaDB configured")

    def install_php_versions(self):
        """Install multiple PHP versions"""
        php_versions = self.cpanel_config.get('php_versions', ['8.1', '8.2'])

        for version in php_versions:
            logger.info(f"Installing PHP {version}")
            clean_version = version.replace('.', '')

            try:
                # Install PHP via EasyApache
                self.run_command(
                    f"/usr/local/cpanel/scripts/install_php_from_ea4_profile ea-php{clean_version}"
                )
            except Exception as e:
                logger.warning(f"Failed to install PHP {version}: {e}")

        # Set default PHP version
        if php_versions:
            default_php = php_versions[-1].replace('.', '')
            self.run_command(f"/usr/local/cpanel/bin/whmapi1 php_set_system_default_version version=ea-php{default_php}")

        logger.info("PHP versions installed")

    def configure_nameservers(self):
        """Configure DNS nameservers"""
        ns1 = self.cpanel_config.get('nameserver1', f"ns1.{self.system_config.get('hostname')}")
        ns2 = self.cpanel_config.get('nameserver2', f"ns2.{self.system_config.get('hostname')}")

        # Set nameservers in WHM
        self.run_command(f'/usr/local/cpanel/bin/whmapi1 setnameserverconfig ns={ns1} ns2={ns2}')

        # Configure BIND
        self.run_command("/usr/local/cpanel/scripts/fixndc")
        self.run_command("/usr/local/cpanel/scripts/rebuilddnsconfig")

        logger.info(f"Nameservers configured: {ns1}, {ns2}")

    def harden_exim(self):
        """Harden Exim mail server"""
        exim_config_additions = """
# Anti-spam and security settings
acl_smtp_mail = acl_check_mail
acl_smtp_rcpt = acl_check_rcpt
acl_smtp_data = acl_check_data

# Rate limiting
smtp_accept_max = 50
smtp_accept_max_per_host = 10
smtp_accept_queue_per_connection = 50

# Authentication
auth_advertise_hosts = ${if eq {$tls_cipher}{}{}{*}}

# TLS settings
tls_advertise_hosts = *
tls_certificate = /etc/ssl/certs/exim.pem
tls_privatekey = /etc/ssl/private/exim.key

# SPF checking
spf_check_helo = true
spf_guess = v=spf1

# DKIM
dkim_verify = true
"""

        exim_conf = "/etc/exim.conf.local"
        with open(exim_conf, "a") as f:
            f.write(exim_config_additions)

        # Rebuild Exim configuration
        self.run_command("/usr/local/cpanel/scripts/buildeximconf")
        self.run_command("systemctl restart exim")

        # Enable SpamAssassin
        self.run_command("/usr/local/cpanel/scripts/autoinstall_spamassassin")

        logger.info("Exim mail server hardened")

    def configure_webserver(self):
        """Configure Apache/LiteSpeed optimization"""
        # Install ModSecurity
        self.run_command("/usr/local/cpanel/scripts/modsec_vendor add https://www.modsecurity.org/crs/modsecurity_crs_10_setup.conf.txt")

        # Configure Apache MPM
        apache_config = """
<IfModule mpm_prefork_module>
    StartServers             5
    MinSpareServers          5
    MaxSpareServers         10
    MaxRequestWorkers      150
    MaxConnectionsPerChild   0
</IfModule>

<IfModule mpm_worker_module>
    StartServers             2
    MinSpareThreads         25
    MaxSpareThreads         75
    ThreadLimit             64
    ThreadsPerChild         25
    MaxRequestWorkers      150
    MaxConnectionsPerChild   0
</IfModule>
"""

        with open("/etc/apache2/conf.d/mpm.conf", "w") as f:
            f.write(apache_config)

        # Restart Apache
        self.run_command("/usr/local/cpanel/scripts/restartsrv_httpd")

        logger.info("Web server configured and optimized")

    def setup_api(self):
        """Setup WHM API access"""
        # Generate API token
        result = self.run_command(
            "/usr/local/cpanel/bin/whmapi1 api_token_create token_name=security_framework"
        )

        # Save API token
        api_token_file = Path("/opt/vps-security-framework/config/.whm_api_token")
        api_token_file.parent.mkdir(parents=True, exist_ok=True)

        # Parse token from result (simplified - in production, use proper parsing)
        if "token" in result.stdout:
            with open(api_token_file, "w") as f:
                f.write(result.stdout)
            os.chmod(api_token_file, 0o600)

        logger.info("WHM API configured")

    def apply_security_patches(self):
        """Apply security patches and hardening"""
        security_commands = [
            # Disable compiler access
            "/usr/local/cpanel/scripts/compilers off",

            # Enable cPHulk
            "/usr/local/cpanel/bin/whmapi1 configureservice service=cphulkd enabled=1 monitored=1",

            # Configure cPHulk settings
            "/usr/local/cpanel/bin/whmapi1 set_cphulk_config period=3600 maxfailures=5",

            # Enable shell fork bomb protection
            "/usr/local/cpanel/scripts/protect_shell_users",

            # Disable unused services
            "/usr/local/cpanel/scripts/restartsrv_cpdavd --stop",

            # Update cPanel
            "/usr/local/cpanel/scripts/upcp --force",

            # Secure tmp
            "/usr/local/cpanel/scripts/securetmp",

            # Check permissions
            "/usr/local/cpanel/scripts/fixeverything",
        ]

        for cmd in security_commands:
            try:
                self.run_command(cmd)
            except Exception as e:
                logger.warning(f"Security command failed: {cmd} - {e}")

        logger.info("Security patches applied")


def main():
    """Main entry point"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    installer = WHMcPanelInstaller()
    installer.install_all()


if __name__ == '__main__':
    main()
