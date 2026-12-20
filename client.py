import os
import sys
import socket
import struct
import hashlib
import threading
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

# Sunucudaki ile birebir aynı parola olmalı
RAW_SECRET = os.environ.get("VPN_SECRET", "Buraya_Cok_Guclu_Bir_Parola_Yaz_2026")
KEY = hashlib.sha256(RAW_SECRET.encode("utf-8")).digest()

LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 9090


def encrypt(data: bytes) -> bytes:
    iv = os.urandom(16)
    cipher = AES.new(KEY, AES.MODE_CBC, iv)
    encrypted = cipher.encrypt(pad(data, AES.block_size))
    return iv + encrypted


def decrypt(payload: bytes) -> bytes:
    if len(payload) < 32:
        return b""
    iv = payload[:16]
    cipher_text = payload[16:]
    try:
        cipher = AES.new(KEY, AES.MODE_CBC, iv)
        return unpad(cipher.decrypt(cipher_text), AES.block_size)
    except Exception:
        return b""


def recv_exact(sock: socket.socket, num_bytes: int) -> bytes:
    buf = bytearray()
    while len(buf) < num_bytes:
        chunk = sock.recv(num_bytes - len(buf))
        if not chunk:
            return b""
        buf.extend(chunk)
    return bytes(buf)


def send_packet(sock: socket.socket, raw_data: bytes):
    encrypted = encrypt(raw_data)
    header = struct.pack("!I", len(encrypted))
    sock.sendall(header + encrypted)


def recv_packet(sock: socket.socket) -> bytes:
    header = recv_exact(sock, 4)
    if not header:
        return b""
    (length,) = struct.unpack("!I", header)
    if length > 10 * 1024 * 1024:
        return b""
    encrypted = recv_exact(sock, length)
    if not encrypted:
        return b""
    return decrypt(encrypted)


def handle_browser(browser_sock: socket.socket, remote_host: str, remote_port: int):
    server_sock = None
    try:
        browser_sock.settimeout(15.0)
        request = browser_sock.recv(4096)
        if not request:
            return

        lines = request.split(b"\r\n")
        if not lines:
            return

        first_line = lines[0].decode("utf-8", errors="ignore")
        if not first_line.startswith("CONNECT"):
            return

        parts = first_line.split(" ")
        if len(parts) < 2:
            return

        target = parts[1]

        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.settimeout(15.0)
        server_sock.connect((remote_host, remote_port))

        send_packet(server_sock, target.encode("utf-8"))
        response = recv_packet(server_sock)
        if response != b"OK":
            return

        browser_sock.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")

        def browser_to_server():
            while True:
                try:
                    data = browser_sock.recv(16384)
                    if not data:
                        break
                    send_packet(server_sock, data)
                except Exception:
                    break
            try:
                server_sock.shutdown(socket.SHUT_WR)
            except Exception:
                pass

        def server_to_browser():
            while True:
                try:
                    data = recv_packet(server_sock)
                    if not data:
                        break
                    browser_sock.sendall(data)
                except Exception:
                    break
            try:
                browser_sock.shutdown(socket.SHUT_WR)
            except Exception:
                pass

        t1 = threading.Thread(target=browser_to_server, daemon=True)
        t2 = threading.Thread(target=server_to_browser, daemon=True)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

    except Exception:
        pass
    finally:
        if server_sock:
            server_sock.close()
        browser_sock.close()


def run_client(remote_host: str, remote_port: int):
    local_proxy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    local_proxy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    local_proxy.bind((LOCAL_HOST, LOCAL_PORT))
    local_proxy.listen(128)
    print(f"[*] VPN İstemcisi Aktif: {LOCAL_HOST}:{LOCAL_PORT} -> {remote_host}:{remote_port}")
    print("[*] Tarayıcı veya Windows Proxy ayarını 127.0.0.1:9090 yapabilirsin.")

    while True:
        try:
            browser_sock, _ = local_proxy.accept()
            threading.Thread(
                target=handle_browser,
                args=(browser_sock, remote_host, remote_port),
                daemon=True,
            ).start()
        except KeyboardInterrupt:
            print("\n[!] İstemci kapatılıyor...")
            break
        except Exception:
            continue


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım: python client.py <SUNUCU_IP> [SUNUCU_PORT]")
        sys.exit(1)

    r_host = sys.argv[1]
    r_port = int(sys.argv[2]) if len(sys.argv) > 2 else 8585
    run_client(r_host, r_port)
