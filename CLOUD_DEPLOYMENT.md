# Cloud Deployment Guide

This guide deploys the Alzheimer's Memory Assistant on Oracle Cloud Free Tier
using Ubuntu 24.04. The same application layout works on AWS EC2, Azure VM,
DigitalOcean, and other Linux virtual machines.

## 1. Create the VM

Create an Ubuntu 24.04 VM with:

- A public IPv4 address
- At least 2 GB RAM; 4 GB or more is preferable for Ollama
- SSH access using a key pair
- Inbound TCP port `8001` allowed

Oracle Cloud Free Tier users should choose an Always Free eligible shape when
available. Ollama may be slow on small CPU-only instances.

## 2. Open the Cloud Firewall

In Oracle Cloud:

1. Open the VM's Virtual Cloud Network.
2. Open its subnet security list or network security group.
3. Add an ingress rule:
   - Source CIDR: `0.0.0.0/0`
   - IP protocol: TCP
   - Destination port: `8001`

For better security, restrict the source CIDR to trusted networks.

## 3. Connect and Install System Packages

```bash
ssh ubuntu@SERVER_IP

sudo apt update
sudo apt upgrade -y
sudo apt install -y git python3 python3-venv python3-pip ffmpeg \
  libportaudio2 portaudio19-dev curl
```

Allow the port through Ubuntu's firewall when UFW is enabled:

```bash
sudo ufw allow 8001/tcp
sudo ufw status
```

## 4. Install Ollama and Models

```bash
curl -fsSL https://ollama.com/install.sh | sh
sudo systemctl enable --now ollama
ollama pull llama3.2:3b
ollama pull qwen2.5:0.5b
```

Confirm Ollama is responding:

```bash
curl http://localhost:11434/api/tags
```

## 5. Clone the Project

Replace `YOUR_REPOSITORY_URL` with the repository URL:

```bash
sudo mkdir -p /opt/alzheimer-assistant
sudo chown ubuntu:ubuntu /opt/alzheimer-assistant
git clone YOUR_REPOSITORY_URL /opt/alzheimer-assistant
cd /opt/alzheimer-assistant
```

If transferring files instead of using Git:

```bash
scp -r ./alzheimer_ai ubuntu@SERVER_IP:/opt/alzheimer-assistant
```

## 6. Run Setup

```bash
cd /opt/alzheimer-assistant
chmod +x setup.sh
./setup.sh
```

The script starts Uvicorn in the foreground. Verify from another terminal:

```bash
curl http://SERVER_IP:8001/health
```

Expected response:

```json
{"status":"ok"}
```

Press `Ctrl+C` in the setup terminal after verification.

## 7. Configure Secrets

Edit `.env` and replace the demo PIN:

```bash
nano /opt/alzheimer-assistant/.env
```

Example:

```dotenv
CAREGIVER_PIN=CHANGE_THIS_PIN
HOST=0.0.0.0
PORT=8001
```

Protect the file:

```bash
chmod 600 /opt/alzheimer-assistant/.env
```

## 8. Enable the systemd Service

The included service uses user `ubuntu` and project path
`/opt/alzheimer-assistant`. Edit the unit first if either value differs.

```bash
cd /opt/alzheimer-assistant
sudo cp alzheimer-assistant.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now alzheimer-assistant
sudo systemctl status alzheimer-assistant
```

View logs:

```bash
sudo journalctl -u alzheimer-assistant -f
```

Restart after code or configuration changes:

```bash
sudo systemctl restart alzheimer-assistant
```

## 9. Access the Application

Open:

```text
http://SERVER_IP:8001
```

The website and API are served from the same address. No ngrok tunnel or
running laptop is required.

## 10. Backup Persistent Data

```bash
cd /opt/alzheimer-assistant
mkdir -p backups
tar -czf "backups/alzheimer-assistant-$(date +%F-%H%M).tar.gz" \
  structured_memories.json config.json .env memory_classifier.pkl
```

Copy backups to another machine or object-storage service. VM-local backups
alone do not protect against disk or account loss.

## Production Security Notes

- Port `8001` serves plain HTTP. Use Nginx or Caddy with HTTPS before handling
  sensitive real-world data.
- Restrict firewall access when possible.
- Change the default caregiver PIN.
- Apply Ubuntu security updates regularly.
- The current PIN system is intentionally demo-level and does not replace
  production authentication.
