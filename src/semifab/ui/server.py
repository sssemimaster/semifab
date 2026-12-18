"""로컬 브리지 서버: 화면 파일과 /rpc 를 내준다. `python -m semifab.ui.server [포트]`.

Pyodide 대신 같은 파이썬 코드를 이 컴퓨터에서 직접 돌린다(화면 주소에 ?engine=bridge). 화면 파일은 /web, 파이썬 소스는 /src, /data 에서 읽는다.
"""

from __future__ import annotations

import json
import mimetypes
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from semifab.ui import api

ROOT = Path(__file__).resolve().parents[3]
PUBLIC = ("web", "src/semifab", "data")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:  # 조용히
        pass

    def _send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        if path == "/":
            path = "/web/index.html"
        target = (ROOT / path.lstrip("/")).resolve()
        ok = target.is_file() and any(str(target).startswith(str((ROOT / p).resolve()) + "/") for p in PUBLIC) and ".." not in path
        if not ok:
            return self._send(404, b"not found", "text/plain")
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if target.suffix in (".js", ".html", ".css", ".json", ".yaml", ".py"):
            ctype += "; charset=utf-8"
        self._send(200, target.read_bytes(), ctype)

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/rpc":
            return self._send(404, b"{}")
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            out = {"result": api.call(req["worker"], req["method"], req.get("args"))}
        except Exception as exc:  # noqa: BLE001
            out = {"error": f"{type(exc).__name__}: {exc}"}
        self._send(200, json.dumps(out, ensure_ascii=False).encode("utf-8"))


def serve(port: int = 0) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), Handler)
    srv.daemon_threads = True
    print(f"http://127.0.0.1:{srv.server_port}/web/index.html?engine=bridge")
    srv.serve_forever()
