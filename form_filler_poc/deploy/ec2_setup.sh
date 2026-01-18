#!/bin/bash
# EC2 Deployment Script for Form Filler POC
# 
# Prerequisites:
# - Ubuntu 22.04 LTS EC2 instance
# - At least t3.medium (2 vCPU, 4GB RAM) for browser automation
# - Security group with inbound ports: 22 (SSH), 8000 (API)
#
# Usage: 
#   scp -r form_filler_poc user@ec2-host:/home/ubuntu/
#   ssh user@ec2-host
#   cd /home/ubuntu/form_filler_poc/deploy
#   chmod +x ec2_setup.sh && ./ec2_setup.sh

set -e

echo "=========================================="
echo "Form Filler POC - EC2 Setup"
echo "=========================================="

# Update system
echo "[1/7] Updating system packages..."
sudo apt-get update && sudo apt-get upgrade -y

# Install Python 3.11
echo "[2/7] Installing Python 3.11..."
sudo apt-get install -y python3.11 python3.11-venv python3.11-dev python3-pip

# Install Playwright system dependencies
echo "[3/7] Installing browser dependencies..."
sudo apt-get install -y \
    libnss3 \
    libnspr4 \
    libdbus-1-3 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    libpango-1.0-0 \
    libcairo2 \
    fonts-liberation \
    xvfb

# Create app directory
echo "[4/7] Setting up application directory..."
APP_DIR="/opt/form_filler"
sudo mkdir -p $APP_DIR
sudo chown ubuntu:ubuntu $APP_DIR

# Copy application files
cp -r /home/ubuntu/form_filler_poc/* $APP_DIR/

# Setup Python virtual environment
echo "[5/7] Setting up Python environment..."
cd $APP_DIR
python3.11 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Install Playwright browsers
echo "[6/7] Installing Playwright browsers..."
playwright install chromium
playwright install-deps chromium

# Create data directories
mkdir -p data/logs data/jobs

# Create systemd service
echo "[7/7] Creating systemd service..."
sudo tee /etc/systemd/system/form-filler.service > /dev/null <<EOF
[Unit]
Description=Form Filler POC Service
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=$APP_DIR
Environment="PATH=$APP_DIR/.venv/bin:/usr/local/bin:/usr/bin"
Environment="DISPLAY=:99"
ExecStartPre=/usr/bin/Xvfb :99 -screen 0 1920x1080x24 &
ExecStart=$APP_DIR/.venv/bin/python -m form_filler_poc.api
Restart=always
RestartSec=10

# Logging
StandardOutput=append:$APP_DIR/data/logs/service.log
StandardError=append:$APP_DIR/data/logs/service_error.log

[Install]
WantedBy=multi-user.target
EOF

# Create batch processor service
sudo tee /etc/systemd/system/form-filler-batch.service > /dev/null <<EOF
[Unit]
Description=Form Filler Batch Processor
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=$APP_DIR
Environment="PATH=$APP_DIR/.venv/bin:/usr/local/bin:/usr/bin"
Environment="DISPLAY=:99"
ExecStart=$APP_DIR/.venv/bin/python -m form_filler_poc.batch_runner --continuous
Restart=always
RestartSec=30

# Logging
StandardOutput=append:$APP_DIR/data/logs/batch.log
StandardError=append:$APP_DIR/data/logs/batch_error.log

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
sudo systemctl daemon-reload

echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "To start the services:"
echo "  sudo systemctl start form-filler"
echo "  sudo systemctl start form-filler-batch"
echo ""
echo "To enable on boot:"
echo "  sudo systemctl enable form-filler"
echo "  sudo systemctl enable form-filler-batch"
echo ""
echo "To view logs:"
echo "  tail -f $APP_DIR/data/logs/form_filler_*.jsonl"
echo "  journalctl -u form-filler -f"
echo ""
echo "API will be available at: http://your-ec2-ip:8000"
echo ""

