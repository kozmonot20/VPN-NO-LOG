import os
import sys
import socket
import struct
import hashlib
import threading
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

# Anahtarı ortam değişkeninden alır, yoksa varsayılan parolayı 32-byte SHA256 özetine çevirir
RAW_SECRET = os.environ.get("VPN_SECRET", "Buraya_Cok_Guclu_Bir_Parola_Yaz_2026")
KEY = hashlib.sha256(RAW_SECRET.encode("utf-8")).digest()

HOST = "0.0.0.0"
PORT = int(os.environ.get("VPN_PORT", 8585))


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
    if length > 10 * 1024 * 1024:  # 10 MB üstü paket koruması
        return b""
    encrypted = recv_exact(sock, length)
    if not encrypted:
        return b""
    return decrypt(encrypted)


def handle_client(client_sock: socket.socket):
    remote_sock = None
    try:
        client_sock.settimeout(15.0)
        init_data = recv_packet(client_sock)
        if not init_data:
            return

        target_info = init_data.decode("utf-8", errors="ignore")
        if ":" not in target_info:
            return

        host, port = target_info.rsplit(":", 1)
        remote_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        remote_sock.settimeout(15.0)
        remote_sock.connect((host, int(port)))

        send_packet(client_sock, b"OK")

        def client_to_remote():
            while True:
                try:
                    data = recv_packet(client_sock)
                    if not data:
                        break
                    remote_sock.sendall(data)
                except Exception:
                    break
            try:
                remote_sock.shutdown(socket.SHUT_WR)
            except Exception:
                pass

        def remote_to_client():
            while True:
                try:
                    data = remote_sock.recv(16384)
                    if not data:
                        break
                    send_packet(client_sock, data)
                except Exception:
                    break
            try:
                client_sock.shutdown(socket.SHUT_WR)
            except Exception:
                pass

        t1 = threading.Thread(target=client_to_remote, daemon=True)
        t2 = threading.Thread(target=remote_to_client, daemon=True)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

    except Exception:
        pass
    finally:
        if remote_sock:
            remote_sock.close()
        client_sock.close()


def run_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(128)
    print(f"[*] VPN Sunucusu Aktif ({HOST}:{PORT}) - NO-LOG Modu")

    while True:
        try:
            client_sock, _ = server.accept()
            threading.Thread(target=handle_client, args=(client_sock,), daemon=True).start()
        except KeyboardInterrupt:
            print("\n[!] Sunucu kapatılıyor...")
            break
        except Exception:
            continue


if __name__ == "__main__":
    run_server()
