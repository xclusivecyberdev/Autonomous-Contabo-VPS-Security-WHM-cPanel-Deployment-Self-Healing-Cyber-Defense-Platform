# Quick Start Guide

## Get Up and Running in Minutes

This guide will help you install and configure the Autonomous VPS Security Framework as quickly as possible.

## One-Line Installation

```bash
curl -sSL https://raw.githubusercontent.com/xclusivecyberdev/Autonomous-Contabo-VPS-Security-WHM-cPanel-Deployment-Self-Healing-Cyber-Defense-Platform/main/install.sh | sudo bash
```

## What Happens During Installation?

1. ✓ System requirements check
2. ✓ Package updates
3. ✓ Dependency installation
4. ✓ Docker installation
5. ✓ Framework installation
6. ✓ Interactive configuration wizard
7. ✓ Database setup
8. ✓ Service initialization
9. ✓ Firewall configuration
10. ✓ Security hardening

## Installation Time

- **Basic Installation**: 5-10 minutes
- **With WHM/cPanel**: 1-3 hours (cPanel installation is lengthy)
- **Full Configuration**: Additional 15-30 minutes

## Post-Installation Access

### Dashboard
- URL: `https://YOUR_VPS_IP:8443`
- Login with admin email and password set during installation

### API
- URL: `https://YOUR_VPS_IP:8000/api/docs`
- Interactive API documentation

### WHM/cPanel (if installed)
- WHM: `https://YOUR_VPS_IP:2087`
- cPanel: `https://YOUR_VPS_IP:2083`

## Essential Commands

### Check Service Status
```bash
sudo systemctl status vps-security-api
sudo systemctl status vps-security-threat-hunter
sudo systemctl status vps-security-orchestrator
```

### View Logs
```bash
# Main log
sudo tail -f /var/log/vps-security/main.log

# Threat hunter log
sudo tail -f /var/log/vps-security/threat_hunter.log

# API log
sudo tail -f /var/log/vps-security/api.log
```

### Restart Services
```bash
sudo systemctl restart vps-security-api
sudo systemctl restart vps-security-threat-hunter
sudo systemctl restart vps-security-orchestrator
```

### View Blocked IPs
```bash
sudo csf -g  # List denied IPs
```

### Unblock an IP
```bash
sudo csf -dr IP_ADDRESS
sudo csf -tr IP_ADDRESS  # Also remove from temp block
```

## Quick Configuration

### Edit Main Configuration
```bash
sudo nano /opt/vps-security-framework/config/main.yaml
```

### Apply Configuration Changes
```bash
sudo systemctl restart vps-security-*
```

## Common Tasks

### Add SSH Allowed IP
```bash
# Edit config
sudo nano /opt/vps-security-framework/config/main.yaml

# Add under security -> ssh_allowed_ips:
#   - "YOUR_IP_ADDRESS"

# Restart services
sudo systemctl restart vps-security-*
```

### Enable Cloudflare
```bash
# Edit config
sudo nano /opt/vps-security-framework/config/main.yaml

# Set cloudflare -> enabled: true
# Add your API token and zone ID

# Run Cloudflare setup
sudo python3 /opt/vps-security-framework/core/integrations/cloudflare/cloudflare_manager.py
```

### View Active Threats
```bash
# Via API
curl -X GET https://localhost:8000/api/v1/security/threats \
  -H "Authorization: Bearer YOUR_TOKEN"

# Via logs
sudo tail -f /var/log/vps-security/threat_hunter.log | grep "Threat detected"
```

### Manual Security Scan
```bash
# Run malware scan
sudo clamscan -r -i /home

# Run vulnerability scan
sudo lynis audit system
```

### Check System Health
```bash
# Via API
curl -X GET https://localhost:8000/api/v1/system/status \
  -H "Authorization: Bearer YOUR_TOKEN"

# Manual check
htop
df -h
free -h
```

## Security Best Practices

### Immediate Actions After Installation

1. **Change Default Passwords**
```bash
# Change admin password
sudo python3 /opt/vps-security-framework/bin/change_password.py

# Change database passwords in config
sudo nano /opt/vps-security-framework/config/main.yaml
```

2. **Configure SSH Keys**
```bash
# On your local machine
ssh-keygen -t ed25519 -C "your_email@example.com"

# Copy to VPS
ssh-copy-id -p YOUR_SSH_PORT root@YOUR_VPS_IP

# Disable password auth (already done if you enabled it in wizard)
```

3. **Review Firewall Rules**
```bash
# Check active rules
sudo csf -l

# Edit CSF config
sudo nano /etc/csf/csf.conf

# Restart CSF
sudo csf -r
```

4. **Enable Two-Factor Authentication**
```bash
# Install Google Authenticator
sudo yum install google-authenticator

# Configure for your user
google-authenticator
```

5. **Configure Alert Email**
```bash
# Edit config
sudo nano /opt/vps-security-framework/config/main.yaml

# Update admin_email
# Update monitoring -> alert_channels -> email
```

## Troubleshooting Quick Fixes

### Can't Access Dashboard
```bash
# Check if service is running
sudo systemctl status vps-security-api

# Check firewall
sudo firewall-cmd --list-ports

# Add port if missing
sudo firewall-cmd --permanent --add-port=8443/tcp
sudo firewall-cmd --reload
```

### High CPU Usage
```bash
# Check processes
htop

# Check logs for issues
sudo tail -f /var/log/vps-security/main.log

# Temporarily reduce scanning frequency
# Edit config and restart services
```

### Database Connection Error
```bash
# Check Docker containers
sudo docker ps

# Restart database
sudo docker-compose -f /opt/vps-security-framework/docker/docker-compose.yml restart postgres

# Check credentials in config
```

## Getting Help

- **Full Documentation**: See [docs/INSTALLATION.md](docs/INSTALLATION.md)
- **API Documentation**: https://YOUR_VPS_IP:8000/api/docs
- **GitHub Issues**: Report bugs and request features
- **Email Support**: support@yourdomain.com

## Next Steps

1. **Review Security Settings**: [docs/SECURITY_HARDENING.md](docs/SECURITY_HARDENING.md)
2. **Configure WHM/cPanel**: [docs/WHM_CPANEL.md](docs/WHM_CPANEL.md)
3. **Setup Cloudflare**: [docs/CLOUDFLARE.md](docs/CLOUDFLARE.md)
4. **Learn About Incident Response**: [docs/INCIDENT_RESPONSE.md](docs/INCIDENT_RESPONSE.md)
5. **Explore the API**: [docs/API.md](docs/API.md)

---

**🚀 Your VPS is now protected! The autonomous security system is monitoring 24/7.**
