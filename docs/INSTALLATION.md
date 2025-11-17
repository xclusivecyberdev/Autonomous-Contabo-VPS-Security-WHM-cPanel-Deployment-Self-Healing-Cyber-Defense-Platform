# Installation Guide

## Autonomous Contabo VPS Security Framework

This guide provides detailed installation instructions for the VPS Security Framework.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Installation](#quick-installation)
3. [Manual Installation](#manual-installation)
4. [Post-Installation](#post-installation)
5. [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements

**Minimum Requirements:**
- 4GB RAM
- 2 CPU cores
- 40GB disk space
- Public IPv4 address

**Recommended Requirements:**
- 8GB RAM
- 4 CPU cores
- 100GB SSD storage
- Public IPv4 and IPv6 addresses

### Supported Operating Systems

- AlmaLinux 8/9
- Rocky Linux 8/9
- CentOS Stream 8/9
- Ubuntu 20.04/22.04 LTS (limited support)

### Required Access

- Root SSH access to the VPS
- Valid WHM/cPanel license (if installing cPanel)
- Cloudflare API token (optional)

## Quick Installation

### One-Line Installation

```bash
curl -sSL https://raw.githubusercontent.com/xclusivecyberdev/Autonomous-Contabo-VPS-Security-WHM-cPanel-Deployment-Self-Healing-Cyber-Defense-Platform/main/install.sh | sudo bash
```

Or clone and install:

```bash
git clone https://github.com/xclusivecyberdev/Autonomous-Contabo-VPS-Security-WHM-cPanel-Deployment-Self-Healing-Cyber-Defense-Platform.git
cd Autonomous-Contabo-VPS-Security-WHM-cPanel-Deployment-Self-Healing-Cyber-Defense-Platform
sudo bash install.sh
```

The installer will:
1. Check system requirements
2. Install dependencies
3. Launch the interactive setup wizard
4. Configure all components
5. Start security services

## Manual Installation

### Step 1: Update System

```bash
# For RHEL-based systems
sudo dnf update -y
sudo dnf upgrade -y

# For Debian-based systems
sudo apt update -y
sudo apt upgrade -y
```

### Step 2: Install Dependencies

```bash
# RHEL-based
sudo dnf install -y python3 python3-pip git curl wget vim \
    net-tools bind-utils tcpdump iptables firewalld fail2ban \
    clamav nmap gcc openssl redis nginx supervisor

# Debian-based
sudo apt install -y python3 python3-pip git curl wget vim \
    net-tools dnsutils tcpdump iptables ufw fail2ban \
    clamav nmap build-essential libssl-dev redis-server nginx supervisor
```

### Step 3: Install Docker

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Start Docker
sudo systemctl enable docker
sudo systemctl start docker
```

### Step 4: Clone Repository

```bash
cd /opt
sudo git clone https://github.com/xclusivecyberdev/Autonomous-Contabo-VPS-Security-WHM-cPanel-Deployment-Self-Healing-Cyber-Defense-Platform.git vps-security-framework
cd vps-security-framework
```

### Step 5: Setup Python Environment

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python packages
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 6: Run Setup Wizard

```bash
sudo python3 bin/setup_wizard.py
```

Answer the prompts:
- VPS IP address
- Hostname (FQDN)
- SSH port
- Security mode (standard/aggressive/paranoid)
- Admin email
- WHM/cPanel installation (yes/no)
- Cloudflare integration (yes/no)
- API keys for threat intelligence

### Step 7: Start Docker Services

```bash
cd docker
sudo docker-compose up -d
```

### Step 8: Initialize Database

```bash
# Run database migrations
cd /opt/vps-security-framework
source venv/bin/activate
alembic upgrade head
```

### Step 9: Start Services

```bash
# Enable and start services
sudo systemctl enable vps-security-api
sudo systemctl enable vps-security-orchestrator
sudo systemctl enable vps-security-threat-hunter

sudo systemctl start vps-security-api
sudo systemctl start vps-security-orchestrator
sudo systemctl start vps-security-threat-hunter
```

### Step 10: Configure Firewall

```bash
# Open required ports
sudo firewall-cmd --permanent --add-service=ssh
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --permanent --add-port=8443/tcp  # Dashboard
sudo firewall-cmd --permanent --add-port=2087/tcp  # WHM
sudo firewall-cmd --permanent --add-port=2083/tcp  # cPanel
sudo firewall-cmd --reload
```

## Post-Installation

### Access the Dashboard

1. **Web Dashboard**: `https://YOUR_VPS_IP:8443`
2. **API Documentation**: `https://YOUR_VPS_IP:8000/api/docs`
3. **WHM**: `https://YOUR_VPS_IP:2087` (if installed)
4. **cPanel**: `https://YOUR_VPS_IP:2083` (if installed)

### Default Credentials

**Dashboard Admin:**
- Username: Your configured admin email
- Password: Set during installation

**Change Password:**
```bash
sudo python3 /opt/vps-security-framework/bin/change_password.py
```

### Verify Installation

Check service status:
```bash
sudo systemctl status vps-security-api
sudo systemctl status vps-security-orchestrator
sudo systemctl status vps-security-threat-hunter
```

Check logs:
```bash
sudo tail -f /var/log/vps-security/main.log
sudo tail -f /var/log/vps-security/threat_hunter.log
sudo tail -f /var/log/vps-security/api.log
```

### Configure Alerts

Edit `/opt/vps-security-framework/config/main.yaml`:

```yaml
monitoring:
  alert_channels:
    email:
      enabled: true
      recipients:
        - admin@example.com
    slack:
      enabled: false
      webhook_url: ""
    discord:
      enabled: false
      webhook_url: ""
```

### Setup Backups

```bash
# Configure automated backups
sudo /opt/vps-security-framework/scripts/setup/configure_backups.sh
```

### SSL Certificates

Generate self-signed certificate (development):
```bash
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /opt/vps-security-framework/config/ssl/key.pem \
  -out /opt/vps-security-framework/config/ssl/cert.pem
```

Or use Let's Encrypt (production):
```bash
sudo certbot certonly --standalone -d your-domain.com
sudo ln -s /etc/letsencrypt/live/your-domain.com/privkey.pem /opt/vps-security-framework/config/ssl/key.pem
sudo ln -s /etc/letsencrypt/live/your-domain.com/fullchain.pem /opt/vps-security-framework/config/ssl/cert.pem
```

## Troubleshooting

### Installation Fails

**Issue**: Dependencies fail to install

**Solution**:
```bash
# Clear package cache
sudo dnf clean all  # or sudo apt clean

# Try manual installation
sudo dnf install -y python3 python3-pip
sudo pip3 install -r requirements.txt
```

### Services Won't Start

**Issue**: Services fail to start

**Solution**:
```bash
# Check logs
sudo journalctl -u vps-security-api -n 50

# Check for port conflicts
sudo netstat -tulpn | grep :8000

# Restart services
sudo systemctl restart vps-security-api
```

### Database Connection Issues

**Issue**: Cannot connect to database

**Solution**:
```bash
# Check Docker containers
sudo docker ps

# Restart database
sudo docker-compose restart postgres

# Check credentials in config
cat /opt/vps-security-framework/config/main.yaml
```

### WHM/cPanel Installation Issues

**Issue**: cPanel installation fails

**Solution**:
```bash
# Check system compatibility
perl /home/cPanel-latest/cpanel

# Review installation logs
tail -f /var/log/cpanel-install.log

# Ensure hostname is set correctly
hostname -f
```

### Firewall Blocks Access

**Issue**: Cannot access dashboard

**Solution**:
```bash
# Check firewall rules
sudo firewall-cmd --list-all

# Temporarily disable firewall
sudo systemctl stop firewalld

# Add rule for dashboard
sudo firewall-cmd --permanent --add-port=8443/tcp
sudo firewall-cmd --reload
```

### High Resource Usage

**Issue**: System using too much resources

**Solution**:
```bash
# Check resource usage
htop

# Reduce log retention
# Edit /opt/vps-security-framework/config/main.yaml
monitoring:
  log_retention_days: 30  # Reduce from 90

# Limit Docker container resources
# Edit docker/docker-compose.yml and add resource limits
```

## Next Steps

After installation:

1. [Review Security Settings](SECURITY_HARDENING.md)
2. [Configure WHM/cPanel](WHM_CPANEL.md)
3. [Setup Cloudflare](CLOUDFLARE.md)
4. [Configure Incident Response](INCIDENT_RESPONSE.md)
5. [Review API Documentation](API.md)

## Getting Help

- **Documentation**: [docs/](.)
- **Issues**: [GitHub Issues](https://github.com/xclusivecyberdev/Autonomous-Contabo-VPS-Security-WHM-cPanel-Deployment-Self-Healing-Cyber-Defense-Platform/issues)
- **Email**: support@yourdomain.com

## Security Note

After installation:
1. Change all default passwords immediately
2. Review and customize firewall rules
3. Configure SSH key authentication
4. Enable two-factor authentication
5. Review security logs regularly

## Updates

To update the framework:

```bash
cd /opt/vps-security-framework
sudo git pull origin main
sudo systemctl restart vps-security-*
```

---

**Installation complete! Your VPS is now protected by autonomous security.**
