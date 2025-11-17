#!/bin/bash

################################################################################
# Autonomous Contabo VPS Security & WHM/cPanel Deployment Framework
# Main Installation Script
# Version: 1.0.0
#
# This script performs the complete installation and configuration of the
# autonomous VPS security framework.
################################################################################

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Installation paths
INSTALL_DIR="/opt/vps-security-framework"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="/var/log/vps-security-install.log"

# Version
VERSION="1.0.0"

################################################################################
# Utility Functions
################################################################################

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1" | tee -a "$LOG_FILE"
}

log_info() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')] INFO:${NC} $1" | tee -a "$LOG_FILE"
}

check_root() {
    if [[ $EUID -ne 0 ]]; then
        log_error "This script must be run as root"
        exit 1
    fi
}

detect_os() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$NAME
        VER=$VERSION_ID
        OS_ID=$ID
    else
        log_error "Cannot detect OS. /etc/os-release not found."
        exit 1
    fi

    log_info "Detected OS: $OS $VER"

    # Check if OS is supported
    case $OS_ID in
        almalinux|rocky|centos|rhel)
            PACKAGE_MANAGER="dnf"
            ;;
        ubuntu|debian)
            PACKAGE_MANAGER="apt"
            ;;
        *)
            log_error "Unsupported OS: $OS"
            exit 1
            ;;
    esac
}

check_system_requirements() {
    log "Checking system requirements..."

    # Check CPU cores
    CPU_CORES=$(nproc)
    if [ "$CPU_CORES" -lt 2 ]; then
        log_warning "Minimum 2 CPU cores recommended. Found: $CPU_CORES"
    else
        log "CPU cores: $CPU_CORES ✓"
    fi

    # Check RAM
    TOTAL_RAM=$(free -g | awk '/^Mem:/{print $2}')
    if [ "$TOTAL_RAM" -lt 4 ]; then
        log_warning "Minimum 4GB RAM recommended. Found: ${TOTAL_RAM}GB"
    else
        log "RAM: ${TOTAL_RAM}GB ✓"
    fi

    # Check disk space
    DISK_SPACE=$(df -BG / | awk 'NR==2 {print $4}' | sed 's/G//')
    if [ "$DISK_SPACE" -lt 20 ]; then
        log_error "Minimum 20GB free disk space required. Found: ${DISK_SPACE}GB"
        exit 1
    else
        log "Free disk space: ${DISK_SPACE}GB ✓"
    fi
}

install_dependencies() {
    log "Installing system dependencies..."

    if [ "$PACKAGE_MANAGER" = "dnf" ]; then
        dnf update -y
        dnf install -y epel-release
        dnf install -y \
            python3 \
            python3-pip \
            python3-devel \
            git \
            curl \
            wget \
            vim \
            net-tools \
            bind-utils \
            tcpdump \
            iptables \
            firewalld \
            fail2ban \
            clamav \
            clamav-update \
            nmap \
            gcc \
            gcc-c++ \
            make \
            openssl \
            openssl-devel \
            libffi-devel \
            postgresql-devel \
            redis \
            nginx \
            supervisor \
            jq \
            htop \
            unzip \
            tar \
            bzip2
    elif [ "$PACKAGE_MANAGER" = "apt" ]; then
        apt update -y
        apt upgrade -y
        apt install -y \
            python3 \
            python3-pip \
            python3-dev \
            git \
            curl \
            wget \
            vim \
            net-tools \
            dnsutils \
            tcpdump \
            iptables \
            ufw \
            fail2ban \
            clamav \
            clamav-daemon \
            nmap \
            build-essential \
            libssl-dev \
            libffi-dev \
            libpq-dev \
            redis-server \
            nginx \
            supervisor \
            jq \
            htop \
            unzip \
            tar \
            bzip2
    fi

    log "System dependencies installed ✓"
}

install_docker() {
    log "Installing Docker..."

    if command -v docker &> /dev/null; then
        log "Docker already installed ✓"
        return
    fi

    if [ "$PACKAGE_MANAGER" = "dnf" ]; then
        dnf install -y dnf-plugins-core
        dnf config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
        dnf install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
    elif [ "$PACKAGE_MANAGER" = "apt" ]; then
        apt install -y ca-certificates gnupg lsb-release
        mkdir -p /etc/apt/keyrings
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
        echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
        apt update -y
        apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
    fi

    systemctl enable docker
    systemctl start docker

    log "Docker installed ✓"
}

setup_python_environment() {
    log "Setting up Python environment..."

    # Upgrade pip
    python3 -m pip install --upgrade pip setuptools wheel

    # Install virtualenv
    python3 -m pip install virtualenv

    log "Python environment setup ✓"
}

copy_files() {
    log "Copying files to installation directory..."

    # Create installation directory
    mkdir -p "$INSTALL_DIR"

    # Copy all files
    cp -r "$REPO_DIR"/* "$INSTALL_DIR"/

    # Set permissions
    chown -R root:root "$INSTALL_DIR"
    chmod -R 755 "$INSTALL_DIR"/bin
    chmod -R 755 "$INSTALL_DIR"/scripts

    log "Files copied ✓"
}

install_python_dependencies() {
    log "Installing Python dependencies..."

    cd "$INSTALL_DIR"

    # Create virtual environment
    python3 -m venv venv
    source venv/bin/activate

    # Install requirements
    pip install --upgrade pip
    pip install -r requirements.txt

    deactivate

    log "Python dependencies installed ✓"
}

setup_databases() {
    log "Setting up databases..."

    # Start Redis
    systemctl enable redis
    systemctl start redis

    # Setup PostgreSQL (via Docker for consistency)
    cd "$INSTALL_DIR/docker"
    docker-compose up -d postgres redis influxdb

    # Wait for PostgreSQL to be ready
    sleep 10

    log "Databases setup ✓"
}

configure_firewall() {
    log "Configuring firewall..."

    # Basic firewall rules (will be enhanced by CSF later)
    if [ "$PACKAGE_MANAGER" = "dnf" ]; then
        systemctl enable firewalld
        systemctl start firewalld
        firewall-cmd --permanent --add-service=ssh
        firewall-cmd --permanent --add-service=http
        firewall-cmd --permanent --add-service=https
        firewall-cmd --permanent --add-port=8443/tcp  # Dashboard
        firewall-cmd --permanent --add-port=2087/tcp  # WHM
        firewall-cmd --permanent --add-port=2083/tcp  # cPanel
        firewall-cmd --reload
    elif [ "$PACKAGE_MANAGER" = "apt" ]; then
        ufw --force enable
        ufw allow ssh
        ufw allow http
        ufw allow https
        ufw allow 8443/tcp  # Dashboard
        ufw allow 2087/tcp  # WHM
        ufw allow 2083/tcp  # cPanel
    fi

    log "Firewall configured ✓"
}

create_systemd_services() {
    log "Creating systemd services..."

    # Create systemd service files
    cat > /etc/systemd/system/vps-security-api.service <<EOF
[Unit]
Description=VPS Security Framework API
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=root
WorkingDirectory=$INSTALL_DIR
Environment="PATH=$INSTALL_DIR/venv/bin"
ExecStart=$INSTALL_DIR/venv/bin/python -m core.api.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    cat > /etc/systemd/system/vps-security-orchestrator.service <<EOF
[Unit]
Description=VPS Security Framework Orchestrator
After=network.target vps-security-api.service

[Service]
Type=simple
User=root
WorkingDirectory=$INSTALL_DIR
Environment="PATH=$INSTALL_DIR/venv/bin"
ExecStart=$INSTALL_DIR/venv/bin/python -m core.automation.orchestrator
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    cat > /etc/systemd/system/vps-security-threat-hunter.service <<EOF
[Unit]
Description=VPS Security Framework Threat Hunter
After=network.target vps-security-api.service

[Service]
Type=simple
User=root
WorkingDirectory=$INSTALL_DIR
Environment="PATH=$INSTALL_DIR/venv/bin"
ExecStart=$INSTALL_DIR/venv/bin/python -m core.security.threat_hunter
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    # Reload systemd
    systemctl daemon-reload

    log "Systemd services created ✓"
}

display_banner() {
    clear
    echo -e "${GREEN}"
    cat << "EOF"
╔═══════════════════════════════════════════════════════════════════════╗
║                                                                       ║
║   █████╗ ██╗   ██╗████████╗ ██████╗ ███╗   ██╗ ██████╗ ███╗   ███╗  ║
║  ██╔══██╗██║   ██║╚══██╔══╝██╔═══██╗████╗  ██║██╔═══██╗████╗ ████║  ║
║  ███████║██║   ██║   ██║   ██║   ██║██╔██╗ ██║██║   ██║██╔████╔██║  ║
║  ██╔══██║██║   ██║   ██║   ██║   ██║██║╚██╗██║██║   ██║██║╚██╔╝██║  ║
║  ██║  ██║╚██████╔╝   ██║   ╚██████╔╝██║ ╚████║╚██████╔╝██║ ╚═╝ ██║  ║
║  ╚═╝  ╚═╝ ╚═════╝    ╚═╝    ╚═════╝ ╚═╝  ╚═══╝ ╚═════╝ ╚═╝     ╚═╝  ║
║                                                                       ║
║          VPS Security & WHM/cPanel Deployment Framework              ║
║                  Self-Healing Cyber Defense Platform                 ║
║                                                                       ║
║                          Version: 1.0.0                              ║
║                                                                       ║
╚═══════════════════════════════════════════════════════════════════════╝
EOF
    echo -e "${NC}"
}

run_setup_wizard() {
    log "Starting setup wizard..."

    cd "$INSTALL_DIR"
    source venv/bin/activate
    python3 bin/setup_wizard.py
    deactivate

    log "Setup wizard completed ✓"
}

start_services() {
    log "Starting services..."

    # Enable and start services
    systemctl enable vps-security-api
    systemctl enable vps-security-orchestrator
    systemctl enable vps-security-threat-hunter

    systemctl start vps-security-api
    systemctl start vps-security-orchestrator
    systemctl start vps-security-threat-hunter

    log "Services started ✓"
}

display_completion() {
    echo -e "\n${GREEN}╔═══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║                                                               ║${NC}"
    echo -e "${GREEN}║  Installation Complete!                                       ║${NC}"
    echo -e "${GREEN}║                                                               ║${NC}"
    echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════╝${NC}\n"

    echo -e "${BLUE}Installation Summary:${NC}"
    echo -e "  Installation Directory: ${GREEN}$INSTALL_DIR${NC}"
    echo -e "  Configuration: ${GREEN}$INSTALL_DIR/config/main.yaml${NC}"
    echo -e "  Logs: ${GREEN}/var/log/vps-security/${NC}"
    echo -e ""
    echo -e "${BLUE}Services Status:${NC}"
    systemctl status vps-security-api --no-pager | head -n 3
    echo -e ""
    echo -e "${BLUE}Access Information:${NC}"
    echo -e "  Web Dashboard: ${GREEN}https://$(hostname -I | awk '{print $1}'):8443${NC}"
    echo -e "  API Endpoint: ${GREEN}https://$(hostname -I | awk '{print $1}'):8000${NC}"
    echo -e ""
    echo -e "${BLUE}Next Steps:${NC}"
    echo -e "  1. Access the dashboard to complete configuration"
    echo -e "  2. Review security settings in $INSTALL_DIR/config/main.yaml"
    echo -e "  3. Check logs: tail -f /var/log/vps-security/main.log"
    echo -e ""
    echo -e "${YELLOW}Important Security Notes:${NC}"
    echo -e "  - Change default admin password immediately"
    echo -e "  - Review firewall rules"
    echo -e "  - Configure backup settings"
    echo -e "  - Enable two-factor authentication"
    echo -e ""
    echo -e "${GREEN}Thank you for using VPS Security Framework!${NC}\n"
}

################################################################################
# Main Installation Flow
################################################################################

main() {
    display_banner

    log "Starting VPS Security Framework installation v$VERSION"

    # Pre-installation checks
    check_root
    detect_os
    check_system_requirements

    # Installation steps
    install_dependencies
    install_docker
    setup_python_environment
    copy_files
    install_python_dependencies
    setup_databases
    configure_firewall
    create_systemd_services

    # Run setup wizard
    run_setup_wizard

    # Start services
    start_services

    # Display completion message
    display_completion

    log "Installation completed successfully!"
}

# Run main installation
main "$@"
