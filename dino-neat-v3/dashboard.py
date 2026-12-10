"""Local-only dashboard, without npm or external dependencies."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Thread
from time import sleep, monotonic

WEB = Path(__file__).with_name("web")

class Dashboard:
    def __init__(self, speed=5):
        self.lock = Lock()
        self.speed = speed
        self.paused = False
        self.data = {"status":"Preparando población"}
        self.server = None
        self.last = 0.

    def publish(self, data, force=False):
        now = monotonic()
        if force or now-self.last >= .075:
            with self.lock:
                self.data = data
            self.last = now

    def pace(self, started, dt):
        while self.paused:
            sleep(.08)
        if self.speed:
            sleep(max(0., dt/self.speed-(monotonic()-started)))

    def start(self, port):
        ui = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_): pass
            def send(self, code, body, kind):
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass
            def do_GET(self):
                if self.path == "/state":
                    with ui.lock:
                        data = {**ui.data, "pace":ui.speed, "paused":ui.paused}
                    self.send(200, json.dumps(data, allow_nan=False).encode(), "application/json")
                elif self.path in ("/", "/app.js", "/style.css"):
                    name = {"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[self.path]
                    kind = {"/":"text/html","/app.js":"text/javascript","/style.css":"text/css"}[self.path]
                    self.send(200,(WEB/name).read_bytes(),kind+"; charset=utf-8")
                else:
                    self.send(404,b"Not found","text/plain")
            def do_POST(self):
                if self.path != "/control" or self.headers.get("Content-Type") != "application/json":
                    self.send(400,b"Invalid request","text/plain"); return
                try:
                    n=int(self.headers.get("Content-Length",0))
                    if not 0<n<=1024: raise ValueError()
                    data=json.loads(self.rfile.read(n))
                    if "speed" in data:
                        v=data["speed"]
                        if v not in (0,1,2,5,10,20): raise ValueError()
                        ui.speed=v
                    if "paused" in data:
                        if not isinstance(data["paused"],bool): raise ValueError()
                        ui.paused=data["paused"]
                    self.send(200,b'{"ok":true}',"application/json")
                except (ValueError, TypeError, KeyError):
                    self.send(400,b"Invalid data","text/plain")
        self.server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
        Thread(target=self.server.serve_forever,daemon=True).start()
        print(f"Panel: http://localhost:{self.server.server_port}",flush=True)
    def close(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
