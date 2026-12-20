import os
import asyncio
import hashlib
from http import HTTPStatus
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
import websockets

RAW_SECRET = os.environ.get("VPN_SECRET", "Buraya_Cok_Guclu_Bir_Parola_Yaz_2026")
KEY = hashlib.sha256(RAW_SECRET.encode("utf-8")).digest()

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 8585))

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

async def process_request(connection, request):
    if request.headers.get("Upgrade", "").lower() != "websocket":
        html = "<html><body><h2>Servis Aktif</h2><p>API Gateway calisiyor.</p></body></html>"
        return connection.respond(HTTPStatus.OK, html)
    return None

async def handle_tunnel(websocket):
    writer = None
    try:
        init_encrypted = await asyncio.wait_for(websocket.recv(), timeout=15.0)
        target_info = decrypt(init_encrypted).decode("utf-8", errors="ignore")
        if ":" not in target_info:
            return

        host, port = target_info.rsplit(":", 1)
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, int(port)), timeout=15.0
        )

        await websocket.send(encrypt(b"OK"))

        async def ws_to_remote():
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

        async def remote_to_ws():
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

        await asyncio.gather(ws_to_remote(), remote_to_ws())

    except Exception:
        pass
    finally:
        if writer:
            try:
                writer.close()
            except Exception:
                pass

async def main():
    print(f"[*] HTTPS/WebSocket VPN Sunucusu Aktif ({HOST}:{PORT}) - NO-LOG")
    async with websockets.serve(
        handle_tunnel,
        HOST,
        PORT,
        process_request=process_request,
        max_size=10 * 1024 * 1024,
    ):
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
