# Alzheimer's Memory Assistant

A local-first memory assistant for patients and caregivers. The FastAPI server
serves the patient/caregiver website, stores structured memories, answers recall
questions, provides comfort responses, generates daily summaries, and manages
caregiver-created reminders.

The application uses deterministic extraction first and calls local Ollama
models only when needed. No cloud AI API is required.

## Architecture

```mermaid
flowchart LR
    Browser[Patient or caregiver browser] -->|HTTP :8001| API[FastAPI app.py]
    API --> Web[web/index.html, CSS, JS]
    API --> Logic[assistant.py]
    Logic --> Memory[structured_memories.json]
    Logic --> Ollama[Local Ollama service]
    API --> Config[Environment variables or config.json]
```

Production requests use one server and one port:

- `GET /` serves the website.
- `POST /ask` stores memories or answers questions.
- `POST /auth/caregiver` checks the caregiver PIN.
- `GET /health` returns `{"status": "ok"}`.

## Requirements

- Python 3.11 or newer
- Ollama running locally or on the same VM
- Ollama models:
  - `llama3.2:3b` for fallback memory extraction
  - `qwen2.5:0.5b` for fallback answering

The FastAPI deployment does not use the server microphone or play audio.
Browser voice features continue to run in the user's browser.

## Configuration

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Available settings:

```dotenv
# Leave blank to use config.json
CAREGIVER_PIN=
HOST=0.0.0.0
PORT=8001
```

`CAREGIVER_PIN` from the environment takes priority over `config.json`. If the
environment variable is absent, the application reads `caregiver_pin` from
`config.json`, then falls back to the demo PIN `1234`.

## Local Development

Windows:

```powershell
xtts_env\Scripts\python.exe -m pip install -r requirements.txt
xtts_env\Scripts\python.exe -m uvicorn app:app --host 0.0.0.0 --port 8001 --reload
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8001 --reload
```

Open `http://localhost:8001`. Check health with:

```bash
curl http://localhost:8001/health
```

Run regression checks:

```bash
python -m py_compile app.py assistant.py
python -m unittest test_people_relationships.py
python run_evaluation.py
```

## Linux Setup

On Ubuntu, install system packages first:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip ffmpeg libportaudio2 portaudio19-dev
```

Then run:

```bash
chmod +x setup.sh
./setup.sh
```

`setup.sh` creates `.venv`, installs dependencies, creates required folders,
checks `config.json`, creates `.env` when missing, and starts Uvicorn.

## Production Deployment

The included systemd unit assumes:

- Project path: `/opt/alzheimer-assistant`
- Linux user/group: `ubuntu`
- Port: `8001`

Install and enable it:

```bash
sudo cp alzheimer-assistant.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now alzheimer-assistant
sudo systemctl status alzheimer-assistant
```

If the project path or service user differs, edit
`alzheimer-assistant.service` before copying it.

See [CLOUD_DEPLOYMENT.md](CLOUD_DEPLOYMENT.md) for the full Oracle Cloud and
generic Linux VM procedure.

## Backups

The important persistent files are:

- `structured_memories.json`
- `config.json`
- `.env`
- `memory_classifier.pkl`

Create a dated backup:

```bash
mkdir -p backups
tar -czf "backups/alzheimer-assistant-$(date +%F-%H%M).tar.gz" \
  structured_memories.json config.json .env memory_classifier.pkl
```

Copy backups off the VM regularly. For example:

```bash
scp ubuntu@SERVER_IP:/opt/alzheimer-assistant/backups/*.tar.gz ./backups/
```

Restore by stopping the service, extracting the archive into the project
directory, fixing ownership, and restarting:

```bash
sudo systemctl stop alzheimer-assistant
sudo tar -xzf BACKUP_FILE.tar.gz -C /opt/alzheimer-assistant
sudo chown -R ubuntu:ubuntu /opt/alzheimer-assistant
sudo systemctl start alzheimer-assistant
```

## Notes

- The caregiver PIN is demo-level authentication, not full account security.
- Exposing port `8001` directly uses plain HTTP. Add HTTPS through a reverse
  proxy before storing sensitive real-world information.
- Ollama model quality and response time depend on VM memory and CPU.
- Coqui XTTS helper scripts are legacy optional tools and are not required by
  the FastAPI cloud service.
