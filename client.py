import os
import sys
import ssl
import asyncio
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
import websockets

RAW_SECRET = os.environ.get("VPN_SECRET", "Buraya_Cok_Guclu_Bir_Parola_Yaz_2026")
KEY = hashlib.sha256(RAW_SECRET.encode("utf-8")).digest()

LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 9090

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

async def handle_browser(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, ws_url: str):
    try:
        request = await asyncio.wait_for(reader.read(4096), timeout=15.0)
        if not request:
            return

        first_line = request.split(b"\r\n")[0].decode("utf-8", errors="ignore")
        if not first_line.startswith("CONNECT"):
            return

        parts = first_line.split(" ")
        if len(parts) < 2:
            return
        target = parts[1]

        # Trafiği sıradan bir tarayıcı HTTPS/WebSocket isteği gibi maskele
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
            "Origin": ws_url.replace("wss://", "https://").replace("ws://", "http://")
        }

        ssl_ctx = ssl.create_default_context() if ws_url.startswith("wss://") else None

        async with websockets.connect(
            ws_url,
            additional_headers=headers,
            ssl=ssl_ctx,
            max_size=10 * 1024 * 1024
        ) as websocket:
            await websocket.send(encrypt(target.encode("utf-8")))
            resp = await asyncio.wait_for(websocket.recv(), timeout=15.0)
            if decrypt(resp) != b"OK":
                return

            writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            await writer.drain()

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
    server = await asyncio.start_server(
        lambda r, w: handle_browser(r, w, ws_url), LOCAL_HOST, LOCAL_PORT
    )
    print(f"[*] HTTPS Maskeli VPN İstemcisi Aktif: {LOCAL_HOST}:{LOCAL_PORT}")
    print(f"[*] Tünel Hedefi: {ws_url}")
    async with server:
        await server.serve_forever()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım: python client.py wss://senin-uygulaman.up.railway.app")
        sys.exit(1)

    target_url = sys.argv[1]
    if not target_url.startswith(("ws://", "wss://")):
        target_url = "wss://" + target_url

    asyncio.run(main(target_url))
