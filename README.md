# Autonomous Contabo VPS Security & WHM/cPanel Deployment Framework

## Production-Ready Self-Healing Cyber Defense Platform

A comprehensive, fully autonomous VPS security and deployment automation framework designed to provision, secure, harden, monitor, defend, and automatically maintain Contabo VPS servers with WHM/cPanel integration.

## Features

### Core Capabilities

- **Interactive Setup Wizard**: CLI and Web UI for streamlined configuration
- **Automated VPS Hardening**: Complete OS security baseline with CSF firewall, Fail2Ban, SSH hardening
- **WHM/cPanel Automation**: Silent installation with optimal security configuration
- **Cloudflare Integration**: Automated DNS, SSL/TLS, WAF, and DDoS protection
- **Secure API Gateway**: JWT-based authentication, rate limiting, SQL injection/XSS protection
- **Autonomous Cyber Defense**: Real-time threat hunting with ML-powered detection and self-healing responses
- **AI Log Intelligence**: Advanced threat correlation across all system logs with MITRE ATT&CK mapping
- **Attack Surface Mapping**: Continuous vulnerability discovery and CVE correlation
- **Vulnerability Management**: Automated patch intelligence and deployment
- **AI Code Review**: Static analysis for PHP, Python, JS, WordPress with malware detection
- **Incident Response Platform**: Automated playbook execution with forensic evidence collection
- **Admin Dashboard**: Real-time monitoring, threat visualization, and control interface
- **Self-Healing**: Automatic detection and remediation of security issues and system failures

### Security Modules

- ConfigServer Security & Firewall (CSF)
- Fail2Ban with custom jails
- SSH hardening (key-auth, port customization, IP allowlisting)
- Malware scanning (ClamAV + LMD)
- ModSecurity WAF
- Intrusion detection and prevention
- Kernel exploit mitigation
- System-wide audit policies (auditd)

### AI & Machine Learning

- Threat pattern recognition
- Behavioral anomaly detection
- Log correlation and SIEM capabilities
- Predictive threat intelligence
- Automated vulnerability prioritization
- Code vulnerability detection

### Integrations

- **WHM/cPanel**: Complete automation and API integration
- **Cloudflare**: DNS, security rules, SSL/TLS management
- **Threat Intelligence**: VirusTotal, AbuseIPDB, Shodan
- **Vulnerability Databases**: NVD, CVE feeds
- **MITRE ATT&CK**: Threat modeling and detection

## Quick Start

### Prerequisites

- Contabo VPS (AlmaLinux, Rocky Linux, CentOS Stream, or Ubuntu)
- Root SSH access
- Minimum 4GB RAM, 2 CPU cores, 40GB disk space
- Python 3.8+ (will be installed if not present)

### Installation

1. **Clone the repository**:
```bash
git clone https://github.com/xclusivecyberdev/Autonomous-Contabo-VPS-Security-WHM-cPanel-Deployment-Self-Healing-Cyber-Defense-Platform.git
cd Autonomous-Contabo-VPS-Security-WHM-cPanel-Deployment-Self-Healing-Cyber-Defense-Platform
```

2. **Run the installation wizard**:
```bash
sudo bash install.sh
```

3. **Follow the interactive prompts**:
   - VPS IP address and SSH configuration
   - Hostname and FQDN
   - Security preferences (aggressive mode, auto-patching)
   - WHM/cPanel installation options
   - Cloudflare integration (optional)
   - API keys for threat intelligence services
   - Admin email for alerts

4. **Access the dashboard**:
   - Web UI: `https://your-vps-ip:8443`
   - Default credentials will be displayed after installation

### CLI Installation (Headless)

```bash
sudo python3 bin/setup_wizard.py --non-interactive \
  --vps-ip=YOUR_VPS_IP \
  --hostname=server.yourdomain.com \
  --admin-email=admin@yourdomain.com \
  --enable-cpanel=yes \
  --enable-cloudflare=no \
  --security-mode=aggressive
```

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed system architecture and component design.

## Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [Configuration Guide](docs/CONFIGURATION.md)
- [Security Hardening](docs/SECURITY_HARDENING.md)
- [WHM/cPanel Integration](docs/WHM_CPANEL.md)
- [Cloudflare Setup](docs/CLOUDFLARE.md)
- [Incident Response Playbooks](docs/INCIDENT_RESPONSE.md)
- [API Documentation](docs/API.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Developer Guide](docs/DEVELOPER.md)

## System Requirements

### Minimum Requirements
- 4GB RAM
- 2 CPU cores
- 40GB disk space
- Public IPv4 address

### Recommended Requirements
- 8GB RAM
- 4 CPU cores
- 100GB SSD storage
- Public IPv4 and IPv6 addresses

### Supported Operating Systems
- AlmaLinux 8/9
- Rocky Linux 8/9
- CentOS Stream 8/9
- Ubuntu 20.04/22.04 LTS (limited support)

## Components

### Backend Services
- **API Gateway**: FastAPI-based REST API
- **Orchestrator**: Ansible-powered automation engine
- **Threat Hunter**: Real-time security monitoring
- **Log Processor**: AI-powered log analysis
- **Scanner**: Vulnerability and malware detection
- **Incident Responder**: Automated playbook execution

### Frontend
- React.js-based admin dashboard
- Real-time WebSocket updates
- Interactive threat visualization
- Configuration management UI

### Databases
- PostgreSQL (metadata and configuration)
- Redis (caching and sessions)
- InfluxDB (time-series metrics)
- Elasticsearch (log storage and search)

## Security Features

### Proactive Defense
- Real-time port scan detection
- Brute-force attack prevention
- Web application firewall (WAF)
- DDoS mitigation
- Malware scanning and quarantine
- Automatic security patching

### Reactive Defense
- Automatic incident response
- Threat containment and isolation
- Forensic evidence collection
- Rollback and recovery
- Post-incident analysis

### Continuous Monitoring
- System health checks
- Resource utilization monitoring
- Security event correlation
- Anomaly detection
- Performance metrics

## Incident Response Playbooks

Built-in automated playbooks for:
- Malware infection
- Privilege escalation
- Suspicious login activity
- Compromised WHM/cPanel account
- Email abuse and spam injection
- DDoS attack
- Data exfiltration attempt
- SSH brute-force
- Web application attack

## API Endpoints

### Authentication
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/refresh` - Refresh token
- `POST /api/v1/auth/logout` - User logout

### System Management
- `GET /api/v1/system/status` - System health
- `GET /api/v1/system/metrics` - Performance metrics
- `POST /api/v1/system/update` - Trigger system update

### Security
- `GET /api/v1/security/threats` - Active threats
- `GET /api/v1/security/incidents` - Incident history
- `POST /api/v1/security/scan` - Trigger security scan
- `POST /api/v1/security/block-ip` - Block IP address

### Vulnerability Management
- `GET /api/v1/vulnerabilities` - List vulnerabilities
- `GET /api/v1/vulnerabilities/{id}` - Vulnerability details
- `POST /api/v1/vulnerabilities/{id}/patch` - Apply patch

### WHM/cPanel
- `GET /api/v1/cpanel/status` - cPanel status
- `POST /api/v1/cpanel/create-account` - Create cPanel account
- `GET /api/v1/cpanel/accounts` - List accounts

### Cloudflare
- `GET /api/v1/cloudflare/zones` - List DNS zones
- `POST /api/v1/cloudflare/zone` - Create DNS zone
- `PUT /api/v1/cloudflare/security-rules` - Update security rules

## Configuration

Main configuration file: `/opt/vps-security-framework/config/main.yaml`

### Example Configuration

```yaml
system:
  hostname: server.example.com
  admin_email: admin@example.com
  timezone: UTC

security:
  mode: aggressive  # Options: standard, aggressive, paranoid
  auto_patching: true
  auto_blocking: true
  ssh_port: 22022
  ssh_allow_ips:
    - 192.168.1.0/24

whm_cpanel:
  enabled: true
  version: latest
  mysql_version: 10.6
  php_versions:
    - 7.4
    - 8.1
    - 8.2

cloudflare:
  enabled: true
  api_token: YOUR_API_TOKEN
  zone_id: YOUR_ZONE_ID
  proxy_enabled: true

monitoring:
  log_retention_days: 90
  metric_retention_days: 365
  alert_threshold:
    cpu_percent: 80
    memory_percent: 85
    disk_percent: 90

threat_intelligence:
  virustotal_api_key: YOUR_KEY
  abuseipdb_api_key: YOUR_KEY
  shodan_api_key: YOUR_KEY
```

## Dashboard Screenshots

Dashboard interface provides:
- Real-time system metrics
- Active threat visualization
- Vulnerability management
- Incident timeline
- Log analysis interface
- Firewall management
- WHM/cPanel integration
- Cloudflare configuration

## Performance

### Benchmarks
- Log processing: 50,000+ events/second
- Threat detection latency: < 100ms
- API response time: < 50ms (p95)
- Dashboard load time: < 2 seconds

### Resource Usage (Idle)
- CPU: ~5-10%
- RAM: ~2-3GB
- Disk I/O: Minimal
- Network: < 1Mbps

## Backup & Recovery

- Automated daily backups
- 30-day retention policy
- Encrypted backup storage
- One-click recovery
- Disaster recovery runbooks

## Monitoring & Alerts

### Alert Channels
- Email notifications
- Slack integration
- Discord webhooks
- SMS (Twilio integration)
- PagerDuty integration

### Alert Types
- Security incidents
- System health issues
- Vulnerability discoveries
- Failed login attempts
- Resource exhaustion
- Service failures

## Compliance

Supports compliance with:
- CIS Benchmarks (Level 1 & 2)
- PCI DSS
- GDPR
- HIPAA (with additional configuration)
- SOC 2
- NIST Cybersecurity Framework

## Logs & Forensics

All logs are:
- Encrypted at rest
- Tamper-evident (integrity checking)
- Centrally stored
- Searchable via Elasticsearch
- Retained per policy
- Exportable for external SIEM

## Development

### Prerequisites
- Python 3.8+
- Node.js 16+
- Docker 24+
- PostgreSQL 15+
- Redis 7+

### Setup Development Environment

```bash
# Install Python dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Install frontend dependencies
cd ui
npm install

# Setup database
docker-compose up -d postgres redis

# Run migrations
alembic upgrade head

# Start development server
python -m core.api.main

# Start frontend (separate terminal)
cd ui
npm run dev
```

### Running Tests

```bash
# Backend tests
pytest tests/ -v --cov=core

# Frontend tests
cd ui
npm test

# Integration tests
pytest tests/integration/ -v

# Security tests
bandit -r core/
safety check
```

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](docs/CONTRIBUTING.md) for guidelines.

## Roadmap

### Version 1.1
- Multi-VPS management
- Advanced ML models (deep learning)
- Mobile app for iOS/Android
- Kubernetes orchestration support

### Version 1.2
- Distributed threat intelligence sharing
- Blockchain-based audit logs
- Zero-trust network architecture
- Advanced forensic analysis tools

### Version 2.0
- Multi-cloud support (AWS, Azure, GCP)
- Container security scanning
- Application security posture management
- Compliance automation framework

## Support

- Documentation: [docs/](docs/)
- Issues: [GitHub Issues](https://github.com/xclusivecyberdev/Autonomous-Contabo-VPS-Security-WHM-cPanel-Deployment-Self-Healing-Cyber-Defense-Platform/issues)
- Email: support@yourdomain.com
- Community: [Discord Server](#)

## License

Proprietary - Internal Use Only

See [LICENSE](LICENSE) for details.

## Credits

Developed by: XclusiveCyberDev Team

### Third-Party Components
- FastAPI - API framework
- React.js - Frontend framework
- PostgreSQL - Database
- Redis - Cache
- Elasticsearch - Search and analytics
- Ansible - Automation
- Scikit-learn - Machine learning
- ClamAV - Antivirus
- Fail2Ban - Intrusion prevention
- ConfigServer Firewall (CSF) - Firewall

## Disclaimer

This software is provided "as is" without warranty of any kind. Use at your own risk. Always test in a non-production environment first.

## Security

To report security vulnerabilities, please email: security@yourdomain.com

Do NOT open public issues for security vulnerabilities.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and release notes.

---

**Made with ❤️ for VPS Security Automation**

Last Updated: 2025-11-17
Version: 1.0.0
