import os
import sys
import ssl
import winreg
import ctypes
import asyncio
import hashlib
import subprocess
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
import websockets

def auto_update():
    if "--no-update" in sys.argv:
        return
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        res = subprocess.run(
            ["git", "pull"],
            cwd=base_dir,
            capture_output=True,
            text=True,
            timeout=10
        )
        if res.returncode == 0 and "Already up to date." not in res.stdout:
            print("[*] Yeni sürüm GitHub'dan indirildi! Yeniden başlatılıyor...")
            os.execv(sys.executable, [sys.executable] + sys.argv + ["--no-update"])
    except Exception:
        pass

if __name__ == "__main__":
    auto_update()

RAW_SECRET = os.environ.get("VPN_SECRET", "Buraya_Cok_Guclu_Bir_Parola_Yaz_2026")
KEY = hashlib.sha256(RAW_SECRET.encode("utf-8")).digest()

LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 9090
DEFAULT_SERVER = "wss://vpn-no-log-production.up.railway.app"
TUNNEL_LIMIT = asyncio.Semaphore(20)

def set_windows_proxy(enable: bool, proxy_address: str = "127.0.0.1:9090"):
    if os.name != "nt":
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
        durum = "AÇILDI (127.0.0.1:9090)" if enable else "KAPATILDI (Normal İnternet)"
        print(f"[*] Windows Sistem Proxy Ayarı Otomatik {durum}")
    except Exception as e:
        print(f"[!] Proxy ayarı güncellenemedi: {e}")

def encrypt(data: bytes) -> bytes:
    iv = os.urandom(16)
    cipher = AES.new(KEY, AES.MODE_CBC, iv)
    return iv + cipher.encrypt(pad(data, AES.block_size))

def decrypt(payload: bytes) -> bytes:
    if len(payload) < 32:
        return b""
    iv, cipher_text = payload[:16], payload[16:]
    try:
        cipher = AES.new(KEY, AES.MODE_CBC, iv)
        return unpad(cipher.decrypt(cipher_text), AES.block_size)
    except Exception:
        return b""

async def test_server_connection(ws_url: str) -> bool:
    print("[*] Sunucu tüneli test ediliyor...")
    try:
        ssl_ctx = ssl.create_default_context() if ws_url.startswith("wss://") else None
        async with websockets.connect(
            ws_url, ssl=ssl_ctx, proxy=None, open_timeout=10.0
        ) as ws:
            await ws.send(encrypt(b"example.com:80"))
            resp = await asyncio.wait_for(ws.recv(), timeout=10.0)
            if decrypt(resp) == b"OK":
                print("[+] Sunucu tüneli DOĞRULANDI! Şifreli kanal açık.")
                return True
            else:
                print("[-] Sunucu yanlış şifre veya beklenmeyen yanıt döndürdü.")
                return False
    except Exception as e:
        print(f"[-] Sunucuya bağlanılamadı: {type(e).__name__} -> {e}")
        return False

async def handle_browser(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, ws_url: str):
    async with TUNNEL_LIMIT:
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

            ssl_ctx = ssl.create_default_context() if ws_url.startswith("wss://") else None

            # proxy=None sayesinde istemci kendi sistem proxy'sine takılmadan doğrudan sunucuya çıkar!
            async with websockets.connect(
                ws_url,
                ssl=ssl_ctx,
                proxy=None,
                open_timeout=15.0,
                max_size=10 * 1024 * 1024
            ) as websocket:
                await websocket.send(encrypt(target.encode("utf-8")))
                resp = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                if decrypt(resp) != b"OK":
                    return

                if is_connect:
                    writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                    await writer.drain()
                else:
                    await websocket.send(encrypt(request))

                async def browser_to_ws():
                    try:
                        while True:
                            data = await reader.read(16384)
                            if not data:
                                break
                            await websocket.send(encrypt(data))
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
                            if isinstance(message, bytes):
                                raw = decrypt(message)
                                if not raw:
                                    break
                                writer.write(raw)
                                await writer.drain()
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

async def main(ws_url: str):
    ok = await test_server_connection(ws_url)
    if not ok:
        print("[!] Tünel testi başarısız olduğu için Proxy açılmadı.")
        return

    server = await asyncio.start_server(
        lambda r, w: handle_browser(r, w, ws_url), LOCAL_HOST, LOCAL_PORT
    )
    print("==================================================")
    print(f"[*] VPN-NO-LOG Aktif! Sunucu: {ws_url}")
    print("[*] Kapatmak için Ctrl + C tuşlarına bas.")
    print("==================================================")
    set_windows_proxy(True, f"{LOCAL_HOST}:{LOCAL_PORT}")
    try:
        async with server:
            await server.serve_forever()
    finally:
        set_windows_proxy(False)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--no-update"]
    target_url = args[0] if args else DEFAULT_SERVER
    if not target_url.startswith(("ws://", "wss://")):
        target_url = "wss://" + target_url

    try:
        asyncio.run(main(target_url))
    except KeyboardInterrupt:
        print("\n[!] VPN temiz bir şekilde kapatıldı.")
        set_windows_proxy(False)
        os._exit(0)
