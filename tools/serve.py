"""Local preview server that mimics GitHub Pages (extensionless .html, 404.html)."""
import http.server, os, sys
ROOT = os.path.abspath(sys.argv[1]); PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8123
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def send_head(self):
        path = self.path.split("?")[0].split("#")[0]
        fs = os.path.join(ROOT, path.lstrip("/"))
        if not os.path.exists(fs) and os.path.exists(fs.rstrip("/") + ".html"):
            self.path = path.rstrip("/") + ".html"
        elif not os.path.exists(fs):
            self.path = "/404.html"
        return super().send_head()
    def log_message(self, fmt, *args):
        if args and str(args[1]).startswith(("4", "5")): sys.stderr.write(fmt % args + "\n")
http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
