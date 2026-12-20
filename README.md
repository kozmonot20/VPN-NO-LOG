# 🛡️ VPN-NO-LOG

**VPN-NO-LOG** encapsulates encrypted traffic inside standard HTTPS / WebSocket (`wss://`) streams to bypass network filters while keeping zero logs.

## ⬇️ Direct Download (Windows)

* 👉 **[Download VPN-NO-LOG.exe (Windows 64-bit)](./VPN-NO-LOG.exe)**

> **Note:** Because this standalone executable is unsigned, Windows SmartScreen may warn you on first launch. Select **"More info" → "Run anyway"** to proceed.

## ✨ Highlights

* **Desktop Interface (`client_gui.py`):** Dark-themed app with one-click connect, session timer, live bandwidth stats, and persistent `config.json` settings.
* **Traffic Camouflage:** Browser HTTP requests receive an API Gateway status page; WebSocket upgrades launch the encrypted tunnel.
* **End-to-End Encryption:** Uses AES-256-CBC with a random 16-byte IV per packet and a SHA-256 derived secret key.
* **System Proxy Automation:** Configures Windows proxy (`127.0.0.1:9090`) on connect and restores defaults when closed.
* **Strict No-Log Design:** Stores zero connection history, IP addresses, or traffic records.

## 📂 Files

* `server.py` — Cloud WebSocket relay and HTTP decoy server.
* `client_gui.py` — Graphical Windows client with traffic counters.
* `client.py` — Terminal client with automatic repository updates.
* `VPN-NO-LOG.exe` — Portable Windows 64-bit executable.
* `requirements.txt` & `Procfile` — Dependencies and cloud deployment config.

## 🚀 Usage

1. **Server:** Deploy to Railway and set your custom `VPN_SECRET` environment variable.
2. **Windows Executable:** Download `VPN-NO-LOG.exe`, enter your `wss://` server URL and password, and click **BAĞLAN**.
3. **From Source:** Clone `https://github.com`, run `pip install -r requirements.txt`, and start `python client_gui.py`.

## ⚠️ Disclaimer
Provided strictly for educational use, privacy research, and authorized testing.
