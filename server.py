import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BOARD_FILE = ROOT / "leaderboard.json"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self):
        if self.path != "/submit":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length).decode("utf-8")
            body = json.loads(raw)
        except Exception:
            self.send_error(400, "Invalid JSON")
            return

        name = str(body.get("name", "")).strip()[:16]
        try:
            score = int(body.get("score", 0))
        except (TypeError, ValueError):
            self.send_error(400, "Invalid score")
            return

        if not name or score < 0 or score > 10_000_000:
            self.send_error(400, "Invalid name or score")
            return

        if not BOARD_FILE.exists():
            BOARD_FILE.write_text("[]\n", encoding="utf-8")

        try:
            scores = json.loads(BOARD_FILE.read_text(encoding="utf-8"))
            if not isinstance(scores, list):
                scores = []
        except Exception:
            scores = []

        scores.append({"name": name, "score": score})
        scores.sort(key=lambda x: x.get("score", 0), reverse=True)
        scores = scores[:50]
        BOARD_FILE.write_text(json.dumps(scores, indent=2) + "\n", encoding="utf-8")

        payload = json.dumps({"ok": True, "leaderboard": scores[:10]}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    if not BOARD_FILE.exists():
        BOARD_FILE.write_text("[]\n", encoding="utf-8")
    print("Serving Space Invaders local test at http://127.0.0.1:8080")
    ThreadingHTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
