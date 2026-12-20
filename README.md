# 🛡️ VPN-NO-LOG

**VPN-NO-LOG** is a lightweight, secure tunneling tool designed to bypass network filtering and deep packet inspection (DPI). It disguises traffic within standard HTTPS / WebSocket (`wss://`) protocol traffic and follows a zero-log (No-Log) principle.

---

## ✨ Key Features

* **🕵️ HTTPS / WebSocket Camouflage:** All tunnel traffic is carried over a standard WebSocket (`wss://`) connection. Normal browser (`HTTP GET`) requests to the server receive a fake *"Service Active - API Gateway is running."* response to evade active detection mechanisms.
* **🔐 Strong End-to-End Encryption:** Each data packet is encrypted using **AES-256-CBC**, with a dynamically generated 16-byte random IV (`os.urandom(16)`) and a key derived using `SHA-256`.
* **🚫 Zero Logging (No-Log):** Neither the client nor the server stores connection history, IP addresses, or traffic logs on disk.
* **🔄 Automatic GitHub Updater (`auto_update`):** Each time the client starts, it checks the GitHub repository and automatically updates itself with `git pull` when a new version is available.
* **⚙️ Automatic Windows Proxy Management:** When `client.py` runs, it automatically configures the Windows system proxy settings (`127.0.0.1:9090`). When closed with `Ctrl + C`, it cleanly restores the previous system settings.
* **☁️ Cloud-Compatible Architecture:** Optimized to run smoothly on free cloud platforms that do not require credit card verification (e.g., Railway).

---

## 🏗️ Architecture

```text
[Browser / Application]
        │  (HTTP/HTTPS Requests -> 127.0.0.1:9090)
        ▼
[client.py (Local Proxy)]
        │  1. Dynamic IV + AES-256-CBC Encryption
        │  2. WebSocket (wss://) Encapsulation (proxy=None)
        ▼
[Cloud Server / Railway (server.py)]
        ├── Normal HTTP Request ──► "API Gateway is running" (Camouflage Page)
        └── WebSocket Upgrade  ──► Decryption ──► Target Server (Internet)
```

---

## 📂 Project Files

* `server.py`: Server script running on the cloud, handling WebSocket tunneling and HTTP camouflage.
* `client.py`: Local proxy running on the user's computer, managing encryption, automatic updates, and the Windows registry (`winreg`).
* `requirements.txt`: Required Python libraries (`pycryptodome`, `websockets`).
* `Procfile`: Startup configuration for cloud deployments (`web: python server.py`).

---

## 🚀 Installation and Usage

### 1. Server Setup (Railway / Cloud)
1. Fork this repository or connect it to your own [Railway](https://railway.app) account.
2. Set a strong encryption password as an environment variable (replacing the default key is recommended).
3. Railway will automatically detect the `Procfile` and `requirements.txt` files and deploy the server.

### 2. Client Setup (Windows)
1. Clone the repository to your computer:
   ```bash
   git clone https://github.com/kozmonot20/VPN-NO-LOG/
   cd VPN-NO-LOG
   ```
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Update the server address in `client.py` to your Railway domain (`wss://your-app-name.up.railway.app`).
4. Start the client:
   ```bash
   python client.py
   ```
   > **Note:** When the program starts, it automatically tests the server connection and enables the Windows proxy setting. To close it, press `Ctrl + C` in the terminal; your proxy settings will be restored automatically.

---

## ⚠️ Legal Disclaimer
This project was developed for educational purposes, network security research, and privacy awareness. Users are solely responsible for any consequences arising from its use.
