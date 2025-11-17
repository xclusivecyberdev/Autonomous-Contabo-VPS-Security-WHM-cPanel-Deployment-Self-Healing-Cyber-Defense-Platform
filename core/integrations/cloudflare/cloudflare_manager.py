"""
Cloudflare Integration Module
Manages DNS, security rules, WAF, and SSL/TLS via Cloudflare API
"""

import logging
import yaml
from typing import Dict, List, Optional
import requests

logger = logging.getLogger(__name__)


class CloudflareManager:
    """Cloudflare API integration and automation"""

    def __init__(self, config_path: str = "/opt/vps-security-framework/config/main.yaml"):
        self.config = self._load_config(config_path)
        self.cf_config = self.config.get('cloudflare', {})
        self.api_token = self.cf_config.get('api_token', '')
        self.zone_id = self.cf_config.get('zone_id', '')
        self.base_url = "https://api.cloudflare.com/client/v4"
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }

    def _load_config(self, path: str) -> Dict:
        """Load configuration"""
        try:
            with open(path, 'r') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            logger.warning(f"Config file not found: {path}")
            return {}

    def _api_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict:
        """Make Cloudflare API request"""
        url = f"{self.base_url}/{endpoint}"

        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=self.headers)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=self.headers, json=data)
            elif method.upper() == 'PUT':
                response = requests.put(url, headers=self.headers, json=data)
            elif method.upper() == 'PATCH':
                response = requests.patch(url, headers=self.headers, json=data)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=self.headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            result = response.json()

            if not result.get('success'):
                raise Exception(f"API error: {result.get('errors')}")

            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"Cloudflare API request failed: {e}")
            raise

    def configure_all(self):
        """Execute all Cloudflare configuration tasks"""
        if not self.cf_config.get('enabled', False):
            logger.info("Cloudflare integration disabled")
            return

        logger.info("Starting Cloudflare configuration...")

        steps = [
            ("Listing zones", self.list_zones),
            ("Configuring DNS records", self.configure_dns),
            ("Setting up security rules", self.configure_security_rules),
            ("Configuring WAF", self.configure_waf),
            ("Setting up rate limiting", self.configure_rate_limiting),
            ("Configuring SSL/TLS", self.configure_ssl),
            ("Enabling DDoS protection", self.configure_ddos_protection),
        ]

        for description, func in steps:
            try:
                logger.info(f"Executing: {description}")
                func()
                logger.info(f"✓ Completed: {description}")
            except Exception as e:
                logger.error(f"✗ Failed: {description} - {str(e)}")

    def list_zones(self) -> List[Dict]:
        """List all Cloudflare zones"""
        result = self._api_request('GET', 'zones')
        zones = result.get('result', [])

        for zone in zones:
            logger.info(f"Zone: {zone['name']} (ID: {zone['id']})")

        return zones

    def get_zone_id(self, domain: str) -> Optional[str]:
        """Get zone ID for a domain"""
        zones = self.list_zones()
        for zone in zones:
            if zone['name'] == domain:
                return zone['id']
        return None

    def configure_dns(self):
        """Configure DNS records"""
        if not self.zone_id:
            logger.warning("No zone ID configured, skipping DNS setup")
            return

        vps_ip = self.config.get('system', {}).get('vps_ip')
        hostname = self.config.get('system', {}).get('hostname', '')
        domain = '.'.join(hostname.split('.')[-2:]) if hostname else ''

        # DNS records to create
        dns_records = [
            {
                'type': 'A',
                'name': '@',
                'content': vps_ip,
                'proxied': self.cf_config.get('proxy_enabled', True),
                'ttl': 1,  # Auto
            },
            {
                'type': 'A',
                'name': 'www',
                'content': vps_ip,
                'proxied': self.cf_config.get('proxy_enabled', True),
                'ttl': 1,
            },
            {
                'type': 'A',
                'name': 'mail',
                'content': vps_ip,
                'proxied': False,  # Mail should not be proxied
                'ttl': 1,
            },
            {
                'type': 'MX',
                'name': '@',
                'content': f'mail.{domain}',
                'priority': 10,
                'ttl': 1,
            },
        ]

        # Create nameserver records
        ns1 = self.config.get('whm_cpanel', {}).get('nameserver1', '')
        ns2 = self.config.get('whm_cpanel', {}).get('nameserver2', '')

        if ns1:
            dns_records.append({
                'type': 'A',
                'name': ns1.split('.')[0],
                'content': vps_ip,
                'proxied': False,
                'ttl': 1,
            })

        if ns2:
            dns_records.append({
                'type': 'A',
                'name': ns2.split('.')[0],
                'content': vps_ip,
                'proxied': False,
                'ttl': 1,
            })

        # Create DNS records
        for record in dns_records:
            try:
                self._api_request('POST', f'zones/{self.zone_id}/dns_records', record)
                logger.info(f"Created DNS record: {record['type']} {record['name']}")
            except Exception as e:
                logger.warning(f"Failed to create DNS record {record['name']}: {e}")

    def configure_security_rules(self):
        """Configure Cloudflare firewall rules"""
        if not self.zone_id:
            return

        # Security rules for cPanel/WHM
        firewall_rules = [
            {
                'description': 'Block admin panel access from non-whitelisted IPs',
                'filter': {
                    'expression': '(http.request.uri.path contains "/cpanel" or http.request.uri.path contains "/whm") and not ip.src in {WHITELIST_IPS}',
                    'paused': False,
                },
                'action': 'block',
            },
            {
                'description': 'Challenge suspicious user agents',
                'filter': {
                    'expression': '(http.user_agent contains "sqlmap" or http.user_agent contains "nikto" or http.user_agent contains "nmap")',
                    'paused': False,
                },
                'action': 'challenge',
            },
            {
                'description': 'Block common attack patterns',
                'filter': {
                    'expression': '(http.request.uri.query contains "union select" or http.request.uri.query contains "wget http" or http.request.uri.query contains "curl http")',
                    'paused': False,
                },
                'action': 'block',
            },
        ]

        # Create firewall rules
        for rule in firewall_rules:
            try:
                # Note: Firewall rules API requires zone-level access
                self._api_request('POST', f'zones/{self.zone_id}/firewall/rules', rule)
                logger.info(f"Created firewall rule: {rule['description']}")
            except Exception as e:
                logger.warning(f"Failed to create firewall rule: {e}")

    def configure_waf(self):
        """Configure Web Application Firewall"""
        if not self.zone_id:
            return

        # Enable WAF
        waf_config = {
            'value': 'on',
        }

        try:
            self._api_request('PATCH', f'zones/{self.zone_id}/settings/waf', waf_config)
            logger.info("WAF enabled")
        except Exception as e:
            logger.warning(f"Failed to enable WAF: {e}")

        # Configure WAF rules for cPanel
        waf_rules = {
            'mode': 'on',  # Can be: on, off, simulate
            'sensitivity': 'medium',  # low, medium, high
        }

        try:
            self._api_request('PATCH', f'zones/{self.zone_id}/firewall/waf', waf_rules)
            logger.info("WAF rules configured")
        except Exception as e:
            logger.warning(f"Failed to configure WAF rules: {e}")

    def configure_rate_limiting(self):
        """Configure rate limiting rules"""
        if not self.zone_id:
            return

        rate_limit_rules = [
            {
                'description': 'Login page rate limiting',
                'match': {
                    'request': {
                        'url': '*/cpanel/login*',
                    },
                },
                'threshold': 5,
                'period': 60,
                'action': {
                    'mode': 'challenge',
                    'timeout': 3600,
                },
            },
            {
                'description': 'API endpoint rate limiting',
                'match': {
                    'request': {
                        'url': '*/api/*',
                    },
                },
                'threshold': 100,
                'period': 60,
                'action': {
                    'mode': 'challenge',
                    'timeout': 600,
                },
            },
        ]

        for rule in rate_limit_rules:
            try:
                self._api_request('POST', f'zones/{self.zone_id}/rate_limits', rule)
                logger.info(f"Created rate limit rule: {rule['description']}")
            except Exception as e:
                logger.warning(f"Failed to create rate limit rule: {e}")

    def configure_ssl(self):
        """Configure SSL/TLS settings"""
        if not self.zone_id:
            return

        # Set SSL mode to Full (Strict)
        ssl_config = {
            'value': 'full',  # Options: off, flexible, full, strict
        }

        try:
            self._api_request('PATCH', f'zones/{self.zone_id}/settings/ssl', ssl_config)
            logger.info("SSL mode configured")
        except Exception as e:
            logger.warning(f"Failed to configure SSL: {e}")

        # Enable Always Use HTTPS
        https_config = {
            'value': 'on',
        }

        try:
            self._api_request('PATCH', f'zones/{self.zone_id}/settings/always_use_https', https_config)
            logger.info("Always Use HTTPS enabled")
        except Exception as e:
            logger.warning(f"Failed to enable Always Use HTTPS: {e}")

        # Enable Automatic HTTPS Rewrites
        https_rewrite_config = {
            'value': 'on',
        }

        try:
            self._api_request('PATCH', f'zones/{self.zone_id}/settings/automatic_https_rewrites', https_rewrite_config)
            logger.info("Automatic HTTPS Rewrites enabled")
        except Exception as e:
            logger.warning(f"Failed to enable HTTPS Rewrites: {e}")

        # Set minimum TLS version to 1.2
        tls_config = {
            'value': '1.2',
        }

        try:
            self._api_request('PATCH', f'zones/{self.zone_id}/settings/min_tls_version', tls_config)
            logger.info("Minimum TLS version set to 1.2")
        except Exception as e:
            logger.warning(f"Failed to set TLS version: {e}")

    def configure_ddos_protection(self):
        """Enable and configure DDoS protection"""
        if not self.zone_id:
            return

        # Enable Under Attack Mode (optional, can be enabled during attacks)
        security_level = {
            'value': 'high',  # Options: essentially_off, low, medium, high, under_attack
        }

        try:
            self._api_request('PATCH', f'zones/{self.zone_id}/settings/security_level', security_level)
            logger.info("Security level set to high")
        except Exception as e:
            logger.warning(f"Failed to set security level: {e}")

        # Enable Browser Integrity Check
        browser_check = {
            'value': 'on',
        }

        try:
            self._api_request('PATCH', f'zones/{self.zone_id}/settings/browser_check', browser_check)
            logger.info("Browser Integrity Check enabled")
        except Exception as e:
            logger.warning(f"Failed to enable Browser Integrity Check: {e}")


def main():
    """Main entry point"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    cf_manager = CloudflareManager()
    cf_manager.configure_all()


if __name__ == '__main__':
    main()
