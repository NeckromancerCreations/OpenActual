"""Serves the mounted disc to the browser view and adapts its old IE pages."""
import json, mimetypes, os, re, secrets, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
IA_OBJECT = re.compile(r"<object[^>]*E358A3BE-6E9A-4BD4-93FB-F95FAA72FC01[^>]*>.*?</object>", re.I | re.S)
IA_SCRIPT = re.compile(r"<script[^>]*\bfor\s*=\s*[\"']?InterActual\b.*?</script>", re.I | re.S)
BLOCKED = (".wmv", ".asx")  # DRM protected HD feature is out of scope


def rewrite(html, token):
    events = bool(IA_OBJECT.search(html))
    html = IA_SCRIPT.sub("", IA_OBJECT.sub("", html))
    with open(os.path.join(HERE, "shim.js"), encoding="utf-8") as f:
        shim = f.read().replace("__TOKEN__", token).replace("__EVENTS__", "true" if events else "false")
    inject = "<script>%s</script>" % shim
    if re.search(r"swf", html, re.I):
        inject += ('<script>window.RufflePlayer={config:{allowScriptAccess:true,autoplay:"on"}};</script>'
                   '<script src="/_ruffle/ruffle.js"></script>')
    m = re.search(r"<head[^>]*>", html, re.I)
    return html[:m.end()] + inject + html[m.end():] if m else inject + html


def inside(root, rel):
    """Resolve rel under root, ignoring case like Windows. None if it escapes or is missing."""
    cur = root
    for part in rel.replace("\\", "/").split("/"):
        if part in ("", "."):
            continue
        if part == ".." or ":" in part:
            return None
        try:
            match = next((n for n in os.listdir(cur) if n.lower() == part.lower()), None)
        except OSError:
            return None
        if match is None:
            return None
        cur = os.path.join(cur, match)
    return cur


def start(disc_root, on_call, get_state):
    token = secrets.token_hex(16)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, body, ctype="application/json", code=200):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            return self.headers.get("Host", "").startswith("127.0.0.1:")

        def do_POST(self):
            if not (self.allowed() and self.headers.get("X-IA") == token and self.path == "/_ia/call"):
                return self.reply(b"", code=403)
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            on_call(d["name"], d["args"])
            self.reply(json.dumps({"state": get_state()}).encode())

        def do_GET(self):
            if not self.allowed():
                return self.reply(b"", code=403)
            path = unquote(urlsplit(self.path).path)
            if path == "/_ia/state":
                if self.headers.get("X-IA") != token:
                    return self.reply(b"", code=403)
                return self.reply(json.dumps(get_state()).encode())
            if path.startswith("/_ruffle/"):
                file = inside(os.path.join(HERE, "ruffle"), path[9:])
            else:
                file = inside(disc_root, path)
            if not file or not os.path.isfile(file) or file.lower().endswith(BLOCKED):
                return self.reply(b"Not found", "text/plain", 404)
            with open(file, "rb") as f:
                data = f.read()
            low = file.lower()
            if low.endswith((".htm", ".html")):
                data = rewrite(data.decode("cp1252", "replace"), token).encode("utf-8")
                return self.reply(data, "text/html; charset=utf-8")
            ctype = ("application/wasm" if low.endswith(".wasm") else
                     "text/javascript" if low.endswith(".js") else
                     mimetypes.guess_type(low)[0] or "application/octet-stream")
            self.reply(data, ctype)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, token
