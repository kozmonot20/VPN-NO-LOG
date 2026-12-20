# 🛡️ VPN-NO-LOG

**VPN-NO-LOG** is a zero-log, lightweight tunneling tool built to bypass deep packet inspection (DPI) and network restrictions by encapsulating encrypted traffic inside standard HTTPS / WebSocket (`wss://`) streams.

## ✨ What's New & Key Features

* **🖥️ Modern Desktop GUI (`client_gui.py`):** Dark-mode graphical interface with one-click connect/disconnect, live session timer, real-time upload/download counters, and built-in server/password settings (`config.json`).
* **📦 Standalone Windows Executable (`.exe`):** Can be packaged into a single portable `.exe` file with PyInstaller—no Python installation required for end users.
* **🕵️ HTTPS / WebSocket Camouflage:** Standard HTTP browser requests to the server return a decoy API Gateway status page, while WebSocket upgrade requests open the encrypted tunnel.
* **🔐 Dynamic-IV AES-256-CBC Encryption:** Every packet uses a fresh 16-byte random IV (`os.urandom(16)`) paired with a `SHA-256` derived key.
* **⚙️ Automatic Windows Proxy Management:** Automatically sets the Windows system proxy (`127.0.0.1:9090`) upon connection and cleanly restores original settings on exit.
* **🚫 Zero Logging (No-Log):** No IP addresses, browsing history, or traffic logs are ever written to disk.

## 📂 Repository Structure

* `server.py` — Cloud WebSocket relay and HTTP camouflage server (Railway ready).
* `client_gui.py` — Modern Tkinter desktop client with `config.json` persistence and traffic stats.
* `client.py` — Lightweight CLI/terminal client with automatic `git pull` updates.
* `requirements.txt` — Core dependencies (`pycryptodome`, `websockets`).
* `Procfile` — Process declaration for cloud hosting (`web: python server.py`).

## 🚀 Quick Start

### 1. Server Deployment (Railway / Cloud)
1. Deploy this repository to [Railway](https://railway.app "Railway cloud platform").
2. Add an environment variable named `VPN_SECRET` with a strong custom passphrase.
3. Copy your generated `wss://` domain URL.

### 2. Desktop Client (GUI or CLI)
```bash
git clone https://github.com
cd VPN-NO-LOG
pip install -r requirements.txt
python client_gui.py
```
Enter your Railway `wss://` URL and `VPN_SECRET` directly inside the app window and click **BAĞLAN (Connect)**. Settings are saved automatically to `config.json`.

### 3. Build Standalone `.exe` (Windows)
```bash
pip install pyinstaller
python -m PyInstaller --onefile --noconsole --name "VPN-NO-LOG" --hidden-import=Crypto.Cipher.AES client_gui.py
```
The compiled executable will appear inside the `dist/` folder.

## ⚠️ Disclaimer
Intended strictly for educational purposes, privacy research, and authorized network testing.
