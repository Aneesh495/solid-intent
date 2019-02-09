"""Loopback editor. The server keeps no project state and serves only packaged files."""

from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.resources import files
from base64 import b64encode

from .bundle import encode, decode
from .intent import Fault
from .session import evaluate, request
from .templates import TEMPLATES

STATIC = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/view.js": ("view.js", "text/javascript"),
    "/measure.js": ("measure.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


def dispatch(payload):
    if not isinstance(payload, dict) or set(payload) != {"text", "profile", "program"}:
        raise Fault("schema", "Expected a design request.")
    text = payload["text"]
    if not isinstance(text, str):
        raise Fault("request", "Expected text.")
    program = request(text, payload["profile"], payload["program"])
    result, artifacts = evaluate(program)
    result["files"] = {name: b64encode(data).decode("ascii") for name, data in artifacts.items()}
    return result


class Editor(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def send(self, status, body, kind="application/json"):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = f"127.0.0.1:{self.server.server_port}"
        return (
            self.headers.get("Host") == host
            and self.headers.get("Origin", "http://" + host) == "http://" + host
        )

    def do_GET(self):
        if not self.allowed():
            return self.send(403, b"{}")
        if self.path == "/templates":
            return self.send(200, encode(TEMPLATES))
        if self.path not in STATIC:
            return self.send(404, b"{}")
        name, kind = STATIC[self.path]
        self.send(200, files("solid").joinpath("web", name).read_bytes(), kind)

    def do_POST(self):
        if (
            not self.allowed()
            or self.path != "/compile"
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send(403, b"{}")
        length = self.headers.get("Content-Length", "")
        if not length.isdecimal() or len(length) > 5 or not 0 < int(length) <= 16384:
            return self.send(413, b"{}")
        try:
            data = decode(self.rfile.read(int(length)))
            result = dispatch(data)
        except Fault as exc:
            return self.send(422, encode(exc.data()))
        self.send(200, encode(result))


def serve(port):
    if not 0 <= port <= 65535:
        raise Fault("port", "Use a port between 0 and 65535.")
    with HTTPServer(("127.0.0.1", port), Editor) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            return 0
