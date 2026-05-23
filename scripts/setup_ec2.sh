#!/usr/bin/env bash
# Run once on a fresh Ubuntu 22.04 EC2 instance:
#   curl -fsSL https://raw.githubusercontent.com/LuisBiss/atomic-ctmc-simulator/main/scripts/setup_ec2.sh | sudo bash

set -euo pipefail

REPO="https://github.com/LuisBiss/atomic-ctmc-simulator.git"
APP_DIR="/opt/atomic"
APP_USER="ubuntu"

echo "==> Installing system packages"
apt-get update -y
apt-get install -y git gcc make python3 python3-venv python3-pip nginx

echo "==> Cloning repository to $APP_DIR"
if [ -d "$APP_DIR/.git" ]; then
  git -C "$APP_DIR" pull
else
  git clone "$REPO" "$APP_DIR"
fi
chown -R "$APP_USER:$APP_USER" "$APP_DIR"

echo "==> Compiling C engine"
make -C "$APP_DIR" core

echo "==> Setting up Python environment"
sudo -u "$APP_USER" python3 -m venv "$APP_DIR/.venv"
sudo -u "$APP_USER" "$APP_DIR/.venv/bin/pip" install --quiet -r "$APP_DIR/api_python/requirements.txt"

echo "==> Creating systemd service: atomic-api"
cat > /etc/systemd/system/atomic-api.service <<'EOF'
[Unit]
Description=Atomic FastAPI Engine
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/opt/atomic
ExecStart=/opt/atomic/.venv/bin/python -m uvicorn api_python.main:app --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

echo "==> Creating systemd service: atomic-site"
cat > /etc/systemd/system/atomic-site.service <<'EOF'
[Unit]
Description=Atomic Flask Site
After=network.target atomic-api.service

[Service]
User=ubuntu
WorkingDirectory=/opt/atomic
Environment=ATOMIC_API_BASE_URL=http://127.0.0.1:8000
ExecStart=/opt/atomic/.venv/bin/python -m flask --app site_flask.app run --host 127.0.0.1 --port 5000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

echo "==> Enabling and starting services"
systemctl daemon-reload
systemctl enable atomic-api atomic-site
systemctl restart atomic-api atomic-site

echo "==> Configuring Nginx"
cat > /etc/nginx/sites-available/atomic <<'EOF'
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 30s;
    }
}
EOF

rm -f /etc/nginx/sites-enabled/default
ln -sf /etc/nginx/sites-available/atomic /etc/nginx/sites-enabled/atomic
nginx -t
systemctl reload nginx

echo ""
echo "==> Waiting for services to be ready..."
sleep 4

echo "==> Health check"
curl -sf http://127.0.0.1:8000/health && echo " FastAPI OK" || echo " FastAPI NOT ready"
curl -sf http://127.0.0.1:5000/ > /dev/null && echo " Flask OK" || echo " Flask NOT ready"
curl -sf http://127.0.0.1:80/ > /dev/null && echo " Nginx OK" || echo " Nginx NOT ready"

echo ""
echo "Setup complete. Visit http://$(curl -sf http://169.254.169.254/latest/meta-data/public-ipv4 || echo '<your-elastic-ip>')"
