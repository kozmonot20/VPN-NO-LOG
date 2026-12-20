import os
import sys
import ssl
import json
import time
import atexit
import winreg
import ctypes
import asyncio
import hashlib
import threading
import tkinter as tk
from tkinter import messagebox
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
import websockets

IS_FROZEN = getattr(sys, "frozen", False)
BASE_DIR = os.path.dirname(os.path.abspath(sys.executable if IS_FROZEN else __file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

DEFAULT_CONFIG = {
    "server_url": "wss://vpn-no-log-production.up.railway.app",
    "secret_key": "Buraya_Cok_Guclu_Bir_Parola_Yaz_2026",
    "local_port": 9090
}

def load_config() -> dict:
    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return {**DEFAULT_CONFIG, **json.load(f)}
    except Exception:
        return DEFAULT_CONFIG.copy()

def save_config(cfg: dict):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4)
    except Exception:
        pass

PROXY_ACTIVE = False

def set_windows_proxy(enable: bool, proxy_address: str = "127.0.0.1:9090"):
    global PROXY_ACTIVE
    if os.name != "nt":
        return
    if not enable and not PROXY_ACTIVE:
        return
    try:
        reg_path = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_WRITE)
        if enable:
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, proxy_address)
        else:
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 0)
        winreg.CloseKey(key)

        internet_set_option = ctypes.windll.Wininet.InternetSetOptionW
        internet_set_option(0, 39, 0, 0)
        internet_set_option(0, 37, 0, 0)
        PROXY_ACTIVE = enable
    except Exception:
        pass

atexit.register(lambda: set_windows_proxy(False))
class VPNCore:
    def __init__(self, ws_url: str, secret: str, local_port: int, on_status, on_traffic):
        self.ws_url = ws_url if ws_url.startswith(("ws://", "wss://")) else "wss://" + ws_url
        self.key = hashlib.sha256(secret.encode("utf-8")).digest()
        self.local_host = "127.0.0.1"
        self.local_port = local_port
        self.on_status = on_status
        self.on_traffic = on_traffic

        self.loop = None
        self.server = None
        self.running = False
        self.semaphore = None

    def encrypt(self, data: bytes) -> bytes:
        iv = os.urandom(16)
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        return iv + cipher.encrypt(pad(data, AES.block_size))

    def decrypt(self, payload: bytes) -> bytes:
        if len(payload) < 32:
            return b""
        iv, cipher_text = payload[:16], payload[16:]
        try:
            cipher = AES.new(self.key, AES.MODE_CBC, iv)
            return unpad(cipher.decrypt(cipher_text), AES.block_size)
        except Exception:
            return b""

    async def test_connection(self) -> bool:
        try:
            ssl_ctx = ssl.create_default_context() if self.ws_url.startswith("wss://") else None
            async with websockets.connect(
                self.ws_url, ssl=ssl_ctx, proxy=None, open_timeout=10.0
            ) as ws:
                await ws.send(self.encrypt(b"example.com:80"))
                resp = await asyncio.wait_for(ws.recv(), timeout=10.0)
                return self.decrypt(resp) == b"OK"
        except Exception:
            return False

    async def handle_browser(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        async with self.semaphore:
            try:
                request = await asyncio.wait_for(reader.read(8192), timeout=10.0)
                if not request:
                    return

                first_line = request.split(b"\r\n")[0].decode("utf-8", errors="ignore")
                parts = first_line.split(" ")
                if len(parts) < 2:
                    return

                method = parts[0].upper()
                is_connect = (method == "CONNECT")

                if is_connect:
                    target = parts[1]
                    if ":" not in target:
                        target += ":443"
                else:
                    url = parts[1]
                    if url.startswith("http://"):
                        host_part = url[7:].split("/", 1)[0]
                        target = host_part if ":" in host_part else f"{host_part}:80"
                    else:
                        return

                ssl_ctx = ssl.create_default_context() if self.ws_url.startswith("wss://") else None

                async with websockets.connect(
                    self.ws_url,
                    ssl=ssl_ctx,
                    proxy=None,
                    open_timeout=15.0,
                    max_size=10 * 1024 * 1024
                ) as websocket:
                    await websocket.send(self.encrypt(target.encode("utf-8")))
                    resp = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                    if self.decrypt(resp) != b"OK":
                        return

                    if is_connect:
                        writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                        await writer.drain()
                    else:
                        await websocket.send(self.encrypt(request))
                        self.on_traffic(len(request), 0)

                    async def browser_to_ws():
                        try:
                            while self.running:
                                data = await reader.read(16384)
                                if not data:
                                    break
                                await websocket.send(self.encrypt(data))
                                self.on_traffic(len(data), 0)
                        except Exception:
                            pass
                        finally:
                            try:
                                await websocket.close()
                            except Exception:
                                pass

                    async def ws_to_browser():
                        try:
                            async for message in websocket:
                                if not self.running:
                                    break
                                if isinstance(message, bytes):
                                    raw = self.decrypt(message)
                                    if not raw:
                                        break
                                    writer.write(raw)
                                    await writer.drain()
                                    self.on_traffic(0, len(raw))
                        except Exception:
                            pass
                        finally:
                            try:
                                writer.close()
                            except Exception:
                                pass

                    await asyncio.gather(browser_to_ws(), ws_to_browser())
            except Exception:
                pass
            finally:
                try:
                    writer.close()
                except Exception:
                    pass

    async def _run(self):
        self.semaphore = asyncio.Semaphore(20)
        self.on_status("connecting", "Sunucu tüneli doğrulanıyor...")
        ok = await self.test_connection()
        if not ok:
            self.running = False
            self.on_status("error", "Sunucuya bağlanılamadı veya parola hatalı!")
            return

        try:
            self.server = await asyncio.start_server(
                self.handle_browser, self.local_host, self.local_port
            )
        except Exception as e:
            self.running = False
            self.on_status("error", f"Yerel port hatası: {e}")
            return

        set_windows_proxy(True, f"{self.local_host}:{self.local_port}")
        self.on_status("connected", "Şifreli Tünel Aktif • No-Log Koruma")

        try:
            async with self.server:
                await self.server.serve_forever()
        except asyncio.CancelledError:
            pass
        finally:
            set_windows_proxy(False)

    def start(self):
        self.running = True
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self._run())
        finally:
            set_windows_proxy(False)
            self.loop.close()

    def stop(self):
        self.running = False
        set_windows_proxy(False)
        if self.loop and self.loop.is_running():
            for task in asyncio.all_tasks(self.loop):
                self.loop.call_soon_threadsafe(task.cancel)
class VPNApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("VPN-NO-LOG")
        self.geometry("400x560")
        self.resizable(False, False)
        self.configure(bg="#0f172a")

        self.config_data = load_config()
        self.vpn_core = None
        self.vpn_thread = None
        self.state = "disconnected"
        self.start_time = None
        self.bytes_up = 0
        self.bytes_down = 0
        self.show_secret = False

        self._build_ui()
        self._update_timers()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        header = tk.Frame(self, bg="#0f172a")
        header.pack(fill="x", padx=24, pady=(22, 10))

        tk.Label(
            header, text="🛡️ VPN-NO-LOG", font=("Segoe UI", 16, "bold"),
            fg="#f8fafc", bg="#0f172a"
        ).pack(side="left")

        tk.Label(
            header, text="AES-256 • WSS", font=("Segoe UI", 9, "bold"),
            fg="#38bdf8", bg="#1e293b", padx=8, pady=3
        ).pack(side="right")

        center_card = tk.Frame(self, bg="#1e293b", highlightbackground="#334155", highlightthickness=1)
        center_card.pack(fill="x", padx=24, pady=10)

        self.power_btn = tk.Button(
            center_card, text="⏻\nBAĞLAN", font=("Segoe UI", 14, "bold"),
            fg="#f8fafc", bg="#2563eb", activebackground="#1d4ed8", activeforeground="#ffffff",
            relief="flat", bd=0, width=14, height=4, cursor="hand2",
            command=self.toggle_connection
        )
        self.power_btn.pack(pady=(22, 12))

        self.status_label = tk.Label(
            center_card, text="● Bağlı Değil", font=("Segoe UI", 11, "bold"),
            fg="#94a3b8", bg="#1e293b"
        )
        self.status_label.pack()

        self.substatus_label = tk.Label(
            center_card, text="Trafiğiniz şu anda şifrelenmiyor", font=("Segoe UI", 9),
            fg="#64748b", bg="#1e293b"
        )
        self.substatus_label.pack(pady=(2, 16))

        stats_frame = tk.Frame(self, bg="#1e293b", highlightbackground="#334155", highlightthickness=1)
        stats_frame.pack(fill="x", padx=24, pady=8)

        for i in range(3):
            stats_frame.columnconfigure(i, weight=1)

        tk.Label(stats_frame, text="SÜRE", font=("Segoe UI", 8, "bold"), fg="#64748b", bg="#1e293b").grid(row=0, column=0, pady=(10, 0))
        tk.Label(stats_frame, text="İNDİRME", font=("Segoe UI", 8, "bold"), fg="#64748b", bg="#1e293b").grid(row=0, column=1, pady=(10, 0))
        tk.Label(stats_frame, text="YÜKLEME", font=("Segoe UI", 8, "bold"), fg="#64748b", bg="#1e293b").grid(row=0, column=2, pady=(10, 0))

        self.time_val = tk.Label(stats_frame, text="00:00:00", font=("Consolas", 11, "bold"), fg="#e2e8f0", bg="#1e293b")
        self.time_val.grid(row=1, column=0, pady=(2, 10))

        self.down_val = tk.Label(stats_frame, text="0.0 MB", font=("Consolas", 11, "bold"), fg="#34d399", bg="#1e293b")
        self.down_val.grid(row=1, column=1, pady=(2, 10))

        self.up_val = tk.Label(stats_frame, text="0.0 MB", font=("Consolas", 11, "bold"), fg="#38bdf8", bg="#1e293b")
        self.up_val.grid(row=1, column=2, pady=(2, 10))

        settings_card = tk.Frame(self, bg="#1e293b", highlightbackground="#334155", highlightthickness=1)
        settings_card.pack(fill="x", padx=24, pady=8)

        tk.Label(
            settings_card, text="Sunucu Adresi (Railway WSS)", font=("Segoe UI", 9, "bold"),
            fg="#cbd5e1", bg="#1e293b"
        ).pack(anchor="w", padx=14, pady=(12, 4))

        self.url_entry = tk.Entry(
            settings_card, font=("Consolas", 9), fg="#f8fafc", bg="#0f172a",
            insertbackground="#f8fafc", relief="flat", bd=6
        )
        self.url_entry.insert(0, self.config_data.get("server_url", ""))
        self.url_entry.pack(fill="x", padx=14)

        tk.Label(
            settings_card, text="Tünel Parolası (VPN_SECRET)", font=("Segoe UI", 9, "bold"),
            fg="#cbd5e1", bg="#1e293b"
        ).pack(anchor="w", padx=14, pady=(10, 4))

        pass_row = tk.Frame(settings_card, bg="#0f172a")
        pass_row.pack(fill="x", padx=14, pady=(0, 14))

        self.secret_entry = tk.Entry(
            pass_row, font=("Consolas", 9), fg="#f8fafc", bg="#0f172a",
            insertbackground="#f8fafc", relief="flat", bd=6, show="•"
        )
        self.secret_entry.insert(0, os.environ.get("VPN_SECRET", self.config_data.get("secret_key", "")))
        self.secret_entry.pack(side="left", fill="x", expand=True)

        self.eye_btn = tk.Button(
            pass_row, text="👁", font=("Segoe UI", 9), fg="#94a3b8", bg="#0f172a",
            activebackground="#1e293b", activeforeground="#f8fafc", relief="flat", bd=0,
            cursor="hand2", command=self._toggle_secret_view
        )
        self.eye_btn.pack(side="right", padx=6)

        tk.Label(
            self, text="Yerel Proxy: 127.0.0.1:9090 • Sıfır Kayıt Politikası",
            font=("Segoe UI", 8), fg="#475569", bg="#0f172a"
        ).pack(side="bottom", pady=10)

    def _toggle_secret_view(self):
        self.show_secret = not self.show_secret
        self.secret_entry.config(show="" if self.show_secret else "•")

    def toggle_connection(self):
        if self.state == "disconnected":
            url = self.url_entry.get().strip()
            secret = self.secret_entry.get().strip()
            if not url or not secret:
                messagebox.showwarning("Eksik Bilgi", "Lütfen sunucu adresini ve parolayı girin.")
                return

            self.config_data["server_url"] = url
            self.config_data["secret_key"] = secret
            save_config(self.config_data)

            self.bytes_up = 0
            self.bytes_down = 0
            self.url_entry.config(state="disabled")
            self.secret_entry.config(state="disabled")

            self.vpn_core = VPNCore(
                ws_url=url,
                secret=secret,
                local_port=int(self.config_data.get("local_port", 9090)),
                on_status=self._on_vpn_status,
                on_traffic=self._on_traffic
            )
            self.vpn_thread = threading.Thread(target=self.vpn_core.start, daemon=True)
            self.vpn_thread.start()
        else:
            self._disconnect()

    def _disconnect(self):
        if self.vpn_core:
            self.vpn_core.stop()
        self.state = "disconnected"
        self.start_time = None
        self.url_entry.config(state="normal")
        self.secret_entry.config(state="normal")
        self.power_btn.config(text="⏻\nBAĞLAN", bg="#2563eb", activebackground="#1d4ed8")
        self.status_label.config(text="● Bağlı Değil", fg="#94a3b8")
        self.substatus_label.config(text="Bağlantı kesildi • Proxy sıfırlandı")

    def _on_vpn_status(self, status: str, message: str):
        def update():
            if status == "connecting":
                self.state = "connecting"
                self.power_btn.config(text="⏳\nBAĞLANIYOR", bg="#d97706", activebackground="#b45309")
                self.status_label.config(text="● Bağlanıyor...", fg="#fbbf24")
                self.substatus_label.config(text=message)
            elif status == "connected":
                self.state = "connected"
                self.start_time = time.time()
                self.power_btn.config(text="🛡️\nBAĞLANTIYI KES", bg="#10b981", activebackground="#059669")
                self.status_label.config(text="● Korunuyor (Bağlı)", fg="#34d399")
                self.substatus_label.config(text=message)
            elif status == "error":
                self._disconnect()
                self.status_label.config(text="● Bağlantı Hatası", fg="#f87171")
                self.substatus_label.config(text=message)
                messagebox.showerror("Bağlantı Hatası", message)

        self.after(0, update)

    def _on_traffic(self, up_bytes: int, down_bytes: int):
        self.bytes_up += up_bytes
        self.bytes_down += down_bytes

    @staticmethod
    def _format_bytes(b: int) -> str:
        if b < 1024 * 1024:
            return f"{b / 1024:.1f} KB"
        return f"{b / (1024 * 1024):.2f} MB"

    def _update_timers(self):
        if self.state == "connected" and self.start_time:
            elapsed = int(time.time() - self.start_time)
            hrs, rem = divmod(elapsed, 3600)
            mins, secs = divmod(rem, 60)
            self.time_val.config(text=f"{hrs:02d}:{mins:02d}:{secs:02d}")
            self.down_val.config(text=self._format_bytes(self.bytes_down))
            self.up_val.config(text=self._format_bytes(self.bytes_up))
        self.after(1000, self._update_timers)

    def _on_close(self):
        if self.vpn_core:
            self.vpn_core.stop()
        set_windows_proxy(False)
        self.destroy()
        os._exit(0)

if __name__ == "__main__":
    app = VPNApp()
    app.mainloop()
