import sys
import socket
import threading
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

KEY = b"KankisVPN_Cok_Gizli_Anahtar_32B!"
IV = b"1234567890123456"

def encrypt(data: bytes) -> bytes:
    if not data: return data
    cipher = AES.new(KEY, AES.MODE_CBC, IV)
    return cipher.encrypt(pad(data, AES.block_size))

def decrypt(cipher_text: bytes) -> bytes:
    if not cipher_text: return cipher_text
    try:
        cipher = AES.new(KEY, AES.MODE_CBC, IV)
        return unpad(cipher.decrypt(cipher_text), AES.block_size)
    except: return b""

# ==================== SUNUCU MODU ====================
def handle_server_client(client_socket):
    try:
        encrypted_init = client_socket.recv(4096)
        if not encrypted_init: return
        target_info = decrypt(encrypted_init).decode('utf-8', errors='ignore')
        if not target_info or ":" not in target_info: return
        
        host, port = target_info.split(":")
        remote_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        remote_socket.connect((host, int(port)))
        client_socket.send(encrypt(b"OK"))
        
        remote_socket.settimeout(5.0); client_socket.settimeout(5.0)
        def forward(source, destination, mode):
            while True:
                try:
                    data = source.recv(16384)
                    if not data: break
                    destination.send(encrypt(data) if mode == "enc" else decrypt(data))
                except: break
        t1 = threading.Thread(target=forward, args=(client_socket, remote_socket, "dec"))
        t2 = threading.Thread(target=forward, args=(remote_socket, client_socket, "enc"))
        t1.start(); t2.start(); t1.join(); t2.join()
    except: pass
    finally: client_socket.close()

def run_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('127.0.0.1', 8585))
    server.listen(100)
    print("[*] Sunucu Modu (8585) Aktif. Patron bekliyor...")
    while True:
        try:
            client_sock, _ = server.accept()
            threading.Thread(target=handle_server_client, args=(client_sock,)).start()
        except: break

# ==================== İSTEMCİ MODU ====================
def handle_browser(browser_socket, remote_host, remote_port):
    try:
        request = browser_socket.recv(4096)
        if not request: return
        lines = request.split(b'\r\n')
        if not lines: return
        first_line = lines[0].decode('utf-8', errors='ignore')
        if not first_line.startswith("CONNECT"): return 
        parts = first_line.split(' ')
        if len(parts) < 2: return
        target = parts[1]
        
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.connect((remote_host, int(remote_port)))
        server_socket.send(encrypt(target.encode('utf-8')))
        
        if decrypt(server_socket.recv(4096)) != b"OK": return
        browser_socket.send(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        
        browser_socket.settimeout(5.0); server_socket.settimeout(5.0)
        def pipe(source, destination, mode):
            while True:
                try:
                    data = source.recv(16384)
                    if not data: break
                    destination.send(encrypt(data) if mode == "enc" else decrypt(data))
                except: break
        t1 = threading.Thread(target=pipe, args=(browser_socket, server_socket, "enc"))
        t2 = threading.Thread(target=pipe, args=(server_socket, browser_socket, "dec"))
        t1.start(); t2.start(); t1.join(); t2.join()
    except: pass
    finally: browser_socket.close()

def run_client(remote_host='127.0.0.1', remote_port=8585):
    local_proxy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    local_proxy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    local_proxy.bind(('127.0.0.1', 9090))
    local_proxy.listen(100)
    print(f"[*] İstemci Modu (9090) Aktif. Hedef: {remote_host}:{remote_port}")
    while True:
        try:
            browser_sock, _ = local_proxy.accept()
            threading.Thread(target=handle_browser, args=(browser_sock, remote_host, remote_port)).start()
        except: break

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == "--server":
        run_server()
    elif len(sys.argv) > 1 and sys.argv[1] == "--client":
        r_host = sys.argv[2] if len(sys.argv) > 2 else '127.0.0.1'
        r_port = sys.argv[3] if len(sys.argv) > 3 else 8585
        run_client(r_host, int(r_port))