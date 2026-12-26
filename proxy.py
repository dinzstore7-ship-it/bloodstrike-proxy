import socket, threading

def relay(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d: break
            b.sendall(d)
    except: pass
    for s in (a, b):
        try: s.close()
        except: pass

def handle(conn):
    conn.settimeout(120)
    data = b""
    while b"\r\n\r\n" not in data:
        c = conn.recv(4096)
        if not c: return conn.close()
        data += c
    first = data.split(b"\r\n")[0].decode(errors="ignore")
    parts = first.split(" ")
    if parts[0] == "CONNECT":
        host, port = parts[1].rsplit(":", 1)
        try:
            up = socket.create_connection((host, int(port)), timeout=30)
        except: return conn.close()
        conn.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        threading.Thread(target=relay, args=(conn, up)).start()
        threading.Thread(target=relay, args=(up, conn)).start()
    else:
        url = parts[1]
        rest = url.split("://", 1)[1]
        host, _, path = rest.partition("/")
        host = host.split("@")[-1].split(":")[0]
        try:
            up = socket.create_connection((host, 80), timeout=30)
        except: return conn.close()
        up.sendall((parts[0] + " /" + path + " HTTP/1.1\r\n").encode())
        for line in data.split(b"\r\n")[1:]:
            if not line or line.lower().startswith(b"proxy-"): continue
            up.sendall(line + b"\r\n")
        up.sendall(b"\r\n")
        relay(up, conn)

def main():
    port = int(__import__("os").environ.get("PORT", 8899))
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(100)
    print("proxy jalan di port", port)
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle, args=(c,)).start()

main()
