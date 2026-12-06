"""A dependency-free localhost control panel for the LAB coordinator."""
from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "LAB-004B"), str(ROOT / "LAB-004C")]
from coordinator import Coordinator  # noqa: E402
from adapters import configure, discover  # noqa: E402

PAGE = """<!doctype html><meta charset=utf-8><title>LAB-004D Control</title>
<style>body{font:14px system-ui;margin:24px;background:#101318;color:#e9edf2}h1{margin:0 0 8px}small{color:#aab4c0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}section{background:#1a2029;border:1px solid #34404e;border-radius:8px;padding:12px}pre{white-space:pre-wrap;max-height:310px;overflow:auto}button{margin:2px;padding:5px 9px}code{color:#9ed0ff}</style>
<h1>LAB-004D · painel local</h1><small>Somente localhost · dados operacionais SQLite · sem percentuais inferidos</small>
<div class=grid><section><h2>Executores</h2><pre id=executors></pre></section><section><h2>Tarefas e recursos</h2><div id=tasks></div></section><section><h2>Checkpoints</h2><pre id=checkpoints></pre></section><section><h2>Eventos</h2><pre id=events></pre></section></div>
<script>
async function action(id,name){let r=await fetch('/api/tasks/'+id+'/'+name,{method:'POST'});let j=await r.json();if(!r.ok)alert(j.error);load()}
function task(t){return `<p><code>#${t.id}</code> ${t.title}<br>estado: <b>${t.state}</b> · IA: ${t.active_executor||'—'} · modelo: ${t.model||'UNVERIFIED'}<br>CPU ${t.cpu_limit} · RAM ${t.memory_mb}MB · PID ${t.pids_limit}<br><button onclick="action(${t.id},'pause')">Pausar</button><button onclick="action(${t.id},'resume')">Continuar</button><button onclick="action(${t.id},'stop')">Parar</button></p>`}
async function load(){let s=await (await fetch('/api/state')).json();executors.textContent=JSON.stringify(s.executors,null,2);tasks.innerHTML=s.tasks.map(task).join('')||'<p>Fila vazia.</p>';checkpoints.textContent=JSON.stringify(s.checkpoints,null,2);events.textContent=JSON.stringify(s.events,null,2)}load();setInterval(load,3000)
</script>"""


class Handler(BaseHTTPRequestHandler):
    def _json(self, value, code=200):
        raw = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

    def log_message(self, *_):
        pass

    @property
    def coord(self): return self.server.coordinator

    def do_GET(self):
        if urlparse(self.path).path == "/":
            raw = PAGE.encode(); self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw); return
        if urlparse(self.path).path == "/api/state":
            probes = discover()
            configure(self.coord, probes)
            rows = [dict(r) for r in self.coord.db.execute("SELECT * FROM tasks ORDER BY id DESC")]
            for row in rows:
                row["model"] = probes.get(row["active_executor"], None).model if row["active_executor"] in probes else None
            state = {"executors": {k: vars(v) for k, v in probes.items()}, "tasks": rows,
                     "checkpoints": [dict(r) for r in self.coord.db.execute("SELECT * FROM checkpoints ORDER BY id DESC LIMIT 50")],
                     "events": [dict(r) for r in self.coord.db.execute("SELECT * FROM activities ORDER BY id DESC LIMIT 100")]}
            return self._json(state)
        return self._json({"error": "not found"}, 404)

    def do_POST(self):
        parts = urlparse(self.path).path.split("/")
        if len(parts) != 5 or parts[:3] != ["", "api", "tasks"]:
            return self._json({"error": "not found"}, 404)
        try:
            task_id, action = int(parts[3]), parts[4]
            if action == "pause": self.coord.pause(task_id)
            elif action == "stop": self.coord.stop(task_id)
            elif action == "resume": self.coord.start(task_id)
            else: return self._json({"error": "unknown action"}, 404)
            return self._json({"ok": True, "task": self.coord.task(task_id)})
        except (KeyError, RuntimeError, ValueError) as exc:
            return self._json({"error": str(exc)}, 409)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--port", type=int, default=8764)
    parser.add_argument("--db", type=Path, default=Path(__file__).with_name("state.sqlite3")); args = parser.parse_args()
    coordinator = Coordinator(args.db)
    server = HTTPServer(("127.0.0.1", args.port), Handler); server.coordinator = coordinator
    print(f"LAB-004D panel: http://127.0.0.1:{args.port}", flush=True)
    try: server.serve_forever()
    finally: coordinator.close(); server.server_close()

if __name__ == "__main__": main()
