"""
fraud_demo_ui.py
================

Small local web UI for the fraud detection demo.

Run:
    python3 fraud_demo_ui.py

Open:
    http://127.0.0.1:8765
"""

from __future__ import annotations

import json
import logging
import os
import threading
import html
from collections import deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

import ingest_transactions
import fraud_alert_router

load_dotenv()


logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO),
)
log = logging.getLogger("fraud_demo_ui")


HOST = os.environ.get("FRAUD_INGEST_UI_HOST", "127.0.0.1")
PORT = int(os.environ.get("FRAUD_INGEST_UI_PORT", "8765"))
AUTO_START_ROUTER = os.environ.get("FRAUD_DEMO_AUTO_START_ROUTER", "true").lower() in {"1", "true", "yes"}
LOG_BUFFER_LINES = int(os.environ.get("FRAUD_INGEST_UI_LOG_LINES", "500"))
STATUS_LOG_LINES = int(os.environ.get("FRAUD_INGEST_UI_STATUS_LOG_LINES", "180"))
MAX_LOG_LINE_CHARS = int(os.environ.get("FRAUD_INGEST_UI_MAX_LOG_LINE_CHARS", "900"))
BASE_DIR = Path(__file__).resolve().parent
TESTCASE_DATA_DIR = BASE_DIR / "testcase_data"


def load_use_cases() -> list[dict[str, Any]]:
    use_cases = []
    for path in sorted(TESTCASE_DATA_DIR.glob("uc*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            log.warning("[UI] failed to load use case %s: %r", path, exc)
            continue

        use_cases.append({
            "id": str(payload.get("set_id") or path.stem),
            "use_case": str(payload.get("use_case") or path.stem.upper()),
            "label": str(payload.get("use_case_label") or path.stem),
            "expected_flag_type": payload.get("expected_flag_type"),
            "expected_score_range": payload.get("expected_score_range"),
            "anomaly_txn_id": payload.get("anomaly_txn_id"),
            "total_txns": payload.get("total_txns"),
            "path": str(path),
        })

    def sort_key(item: dict[str, Any]) -> int:
        digits = "".join(ch for ch in item["id"] if ch.isdigit())
        return int(digits or 0)

    return sorted(use_cases, key=sort_key)


USE_CASES = load_use_cases()
USE_CASE_BY_ID = {item["id"]: item for item in USE_CASES}


state_lock = threading.Lock()
state: dict[str, Any] = {
    "ingest_running": False,
    "last_started_at": None,
    "last_finished_at": None,
    "last_result": None,
    "last_error": None,
    "router_running": False,
    "router_started_at": None,
    "router_error": None,
    "current_use_case": None,
    "current_use_case_label": None,
}
log_buffer: deque[str] = deque(maxlen=LOG_BUFFER_LINES)


def compact_log_line(message: str) -> str:
    if "[SENT] response=" in message:
        message = message.split("[SENT] response=", 1)[0] + "[SENT] response=[truncated for UI]"
    if len(message) > MAX_LOG_LINE_CHARS:
        return message[:MAX_LOG_LINE_CHARS] + " ... [truncated]"
    return message


class UILogHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = compact_log_line(self.format(record))
            with state_lock:
                log_buffer.append(message)
        except Exception:
            self.handleError(record)


ui_log_handler = UILogHandler()
ui_log_handler.setFormatter(logging.Formatter(
    "%(asctime)s %(levelname)-8s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
))
ingest_transactions.log.addHandler(ui_log_handler)
ingest_transactions.log.setLevel(getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO))
fraud_alert_router.log.addHandler(ui_log_handler)
fraud_alert_router.log.setLevel(getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO))


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def snapshot_state() -> dict[str, Any]:
    with state_lock:
        snapshot = dict(state)
        snapshot["logs"] = list(log_buffer)[-STATUS_LOG_LINES:]
        return snapshot


def set_state(**updates: Any) -> None:
    with state_lock:
        state.update(updates)


def run_ingest_job(use_case_id: str) -> None:
    try:
        use_case = USE_CASE_BY_ID[use_case_id]
        log.info("[INGEST] starting from UI use_case=%s file=%s", use_case_id, use_case["path"])
        result = ingest_transactions.ingest_transactions(input_file=use_case["path"])
        set_state(
            ingest_running=False,
            last_finished_at=now_iso(),
            last_result=result,
            last_error=None,
        )
        log.info("[INGEST] finished result=%s", result)
    except Exception as exc:
        log.exception("[INGEST] failed: %r", exc)
        set_state(
            ingest_running=False,
            last_finished_at=now_iso(),
            last_error=repr(exc),
        )


def run_router_job() -> None:
    try:
        log.info("[ROUTER] starting fraud alert router from UI")
        set_state(router_running=True, router_started_at=now_iso(), router_error=None)
        fraud_alert_router.main()
    except BaseException as exc:
        log.exception("[ROUTER] stopped unexpectedly: %r", exc)
        set_state(router_running=False, router_error=repr(exc))


def start_router_once() -> None:
    current = snapshot_state()
    if current.get("router_running") or current.get("router_started_at"):
        return
    thread = threading.Thread(target=run_router_job, name="fraud-alert-router", daemon=True)
    thread.start()


def start_ingest(use_case_id: str) -> tuple[int, dict[str, Any]]:
    if use_case_id not in USE_CASE_BY_ID:
        return 400, {
            "ok": False,
            "message": f"Unknown use case: {use_case_id}",
            "use_cases": USE_CASES,
            "state": snapshot_state(),
        }

    use_case = USE_CASE_BY_ID[use_case_id]
    with state_lock:
        if state["ingest_running"]:
            return 409, {
                "ok": False,
                "message": "Ingestion is already running.",
                "state": dict(state),
            }
        state.update({
            "ingest_running": True,
            "last_started_at": now_iso(),
            "last_finished_at": None,
            "last_result": None,
            "last_error": None,
            "current_use_case": use_case_id,
            "current_use_case_label": use_case["label"],
        })
        log_buffer.append(
            f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} INFO     "
            f"[UI] ingestion requested use_case={use_case_id}"
        )

    thread = threading.Thread(
        target=run_ingest_job,
        args=(use_case_id,),
        name="fraud-ingest-job",
        daemon=True,
    )
    thread.start()
    return 202, {
        "ok": True,
        "message": f"Ingestion started for {use_case['use_case']}.",
        "state": snapshot_state(),
    }


def page_html() -> bytes:
    options_html = "\n".join(
        f'<option value="{html.escape(item["id"])}">'
        f'{html.escape(str(item["use_case"]))} · '
        f'{html.escape(str(item["expected_flag_type"]))}</option>'
        for item in USE_CASES
    )
    use_cases_json = json.dumps(USE_CASES, ensure_ascii=False)
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Transaction Ingestor</title>
  <style>
    :root {{
      --bg: #0b1220;
      --card: #111827;
      --line: #263244;
      --text: #e5edf7;
      --muted: #9fb0c5;
      --accent: #38bdf8;
      --good: #22c55e;
      --bad: #fb7185;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      width: 100%;
      overflow-x: hidden;
      min-height: 100vh;
      font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background:
        radial-gradient(circle at 20% 20%, rgba(56, 189, 248, 0.18), transparent 28rem),
        radial-gradient(circle at 80% 10%, rgba(34, 197, 94, 0.12), transparent 24rem),
        var(--bg);
      color: var(--text);
      display: flex;
      justify-content: center;
      align-items: center;
      padding: 32px;
    }}
    main {{
      width: min(920px, 100%);
      min-width: 0;
      background: rgba(17, 24, 39, 0.88);
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 32px;
      box-shadow: 0 28px 80px rgba(0, 0, 0, 0.35);
    }}
    h1 {{ margin: 0 0 8px; font-size: clamp(40px, 6vw, 76px); letter-spacing: -0.05em; }}
    p {{ color: var(--muted); line-height: 1.6; }}
    .actions {{ margin-top: 24px; display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }}
    .selector {{
      margin-top: 28px;
      display: grid;
      gap: 10px;
    }}
    label {{ color: var(--muted); font-weight: 700; }}
    select {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 14px 16px;
      background: #070d19;
      color: var(--text);
      font-size: 15px;
    }}
    .use-case-label {{
      margin: 0;
      padding: 16px;
      border: 1px solid rgba(56, 189, 248, 0.24);
      border-radius: 16px;
      background: rgba(56, 189, 248, 0.08);
      color: var(--text);
    }}
    button {{
      border: 0;
      border-radius: 999px;
      padding: 16px 24px;
      background: linear-gradient(135deg, var(--accent), #60a5fa);
      color: #07111f;
      font-weight: 800;
      font-size: 16px;
      cursor: pointer;
      transition: transform 0.15s ease, filter 0.15s ease;
    }}
    button:hover {{ transform: translateY(-1px); filter: brightness(1.06); }}
    button:disabled {{ cursor: wait; opacity: 0.6; transform: none; }}
    pre {{
      display: block;
      width: 100%;
      max-width: 100%;
      margin-top: 36px;
      padding: 18px;
      border-radius: 16px;
      background: #070d19;
      border: 1px solid var(--line);
      white-space: pre;
      overflow-x: auto;
      overflow-y: auto;
      min-height: 420px;
      max-height: 58vh;
      font-size: 14px;
      line-height: 1.35;
      overscroll-behavior: contain;
    }}
    .status {{ margin-left: 14px; color: var(--muted); }}
    .ok {{ color: var(--good); }}
    .err {{ color: var(--bad); }}
    @media (max-width: 720px) {{
      .actions {{ align-items: flex-start; flex-direction: column; }}
    }}
  </style>
</head>
<body>
  <main>
    <h1>Transaction Ingestor</h1>
    <p>Choose one use case, ingest its related transactions into Confluent, and watch the live pipeline logs below.</p>

    <div class="selector">
      <label for="useCaseSelect">Use case</label>
      <select id="useCaseSelect">
        {options_html}
      </select>
      <p class="use-case-label" id="useCaseLabel">Loading use case...</p>
    </div>

    <div class="actions">
      <button id="ingestBtn">Ingest Selected Use Case</button>
      <span class="status" id="statusText">Ready</span>
    </div>
    <pre id="output">Waiting for ingestion...</pre>
  </main>

  <script>
    const btn = document.getElementById('ingestBtn');
    const useCaseSelect = document.getElementById('useCaseSelect');
    const useCaseLabel = document.getElementById('useCaseLabel');
    const statusText = document.getElementById('statusText');
    const output = document.getElementById('output');
    const useCases = {use_cases_json};

    let refreshTimer = null;
    let refreshInFlight = false;

    function selectedUseCase() {{
      return useCases.find((item) => item.id === useCaseSelect.value) || useCases[0];
    }}

    function renderUseCaseLabel() {{
      const item = selectedUseCase();
      if (!item) {{
        useCaseLabel.textContent = 'No testcase data found.';
        btn.disabled = true;
        return;
      }}
      useCaseLabel.textContent = `${{item.label}} · anomaly=${{item.anomaly_txn_id || 'n/a'}} · expected=${{item.expected_flag_type || 'n/a'}}/${{item.expected_score_range || 'n/a'}}`;
    }}

    function scheduleRefresh(delay = 1000) {{
      if (refreshTimer) {{
        clearTimeout(refreshTimer);
      }}
      refreshTimer = setTimeout(refreshStatus, delay);
    }}

    async function refreshStatus() {{
      if (refreshInFlight) {{
        scheduleRefresh();
        return;
      }}
      refreshInFlight = true;
      try {{
        const resp = await fetch('/api/status', {{ cache: 'no-store' }});
        if (!resp.ok) {{
          throw new Error(`status ${{resp.status}}`);
        }}
        const data = await resp.json();
        btn.disabled = data.ingest_running || !selectedUseCase();
        useCaseSelect.disabled = data.ingest_running;
        const routerText = data.router_running ? 'Router active' : (data.router_error ? 'Router failed' : 'Router starting');
        if (data.ingest_running) {{
          statusText.textContent = `${{routerText}} · Ingesting...`;
        }} else if (data.last_error) {{
          statusText.textContent = `${{routerText}} · Ingest failed`;
        }} else if (data.last_result) {{
          statusText.textContent = `${{routerText}} · Complete: ${{data.last_result.success}}/${{data.last_result.total}} sent`;
        }} else {{
          statusText.textContent = `${{routerText}} · Ready`;
        }}
        statusText.className = 'status ' + ((data.last_error || data.router_error) ? 'err' : (data.last_result ? 'ok' : ''));
        const lines = data.logs || [];
        if (lines.length) {{
          output.textContent = lines.join('\\n');
          output.scrollTop = output.scrollHeight;
        }} else {{
          output.textContent = 'Waiting for ingestion...';
        }}
      }} catch (err) {{
        statusText.textContent = `Status refresh failed · retrying (${{err.message}})`;
        statusText.className = 'status err';
        if (!output.textContent.trim()) {{
          output.textContent = 'Waiting for logs...';
        }}
      }} finally {{
        refreshInFlight = false;
        scheduleRefresh();
      }}
    }}

    btn.addEventListener('click', async () => {{
      btn.disabled = true;
      statusText.textContent = 'Starting...';
      try {{
        const item = selectedUseCase();
        if (!item) {{
          throw new Error('No testcase data found');
        }}
        const resp = await fetch('/api/ingest', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ use_case: item.id }}),
        }});
        const data = await resp.json();
        output.textContent = data.message || 'Ingestion started.';
      }} catch (err) {{
        statusText.textContent = `Failed to start ingestion (${{err.message}})`;
        statusText.className = 'status err';
      }} finally {{
        scheduleRefresh(100);
      }}
    }});

    useCaseSelect.addEventListener('change', renderUseCaseLabel);
    renderUseCaseLabel();
    scheduleRefresh(0);
  </script>
</body>
</html>"""
    return page.encode("utf-8")


class FraudIngestHandler(BaseHTTPRequestHandler):
    server_version = "FraudIngestUI/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        log.info("[HTTP] " + format, *args)

    def respond_json(self, status_code: int, body: dict[str, Any]) -> None:
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:
        if self.path == "/":
            payload = page_html()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path == "/api/status":
            body = snapshot_state()
            body["use_cases"] = USE_CASES
            self.respond_json(200, body)
            return

        self.respond_json(404, {"ok": False, "message": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/ingest":
            self.respond_json(404, {"ok": False, "message": "Not found"})
            return

        length = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw_body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            payload = {}

        default_use_case = USE_CASES[0]["id"] if USE_CASES else ""
        use_case_id = str(payload.get("use_case") or default_use_case)
        status_code, body = start_ingest(use_case_id)
        self.respond_json(status_code, body)


def main() -> int:
    server = ThreadingHTTPServer((HOST, PORT), FraudIngestHandler)
    log.info("[MAIN] fraud demo UI running at http://%s:%s", HOST, PORT)
    log.info("[MAIN] testcase data: %s (%d use cases)", TESTCASE_DATA_DIR, len(USE_CASES))
    log.info("[MAIN] topic      : %s", ingest_transactions.KAFKA_TOPIC)
    if AUTO_START_ROUTER:
        start_router_once()
    else:
        log.info("[MAIN] router auto-start disabled")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("[MAIN] stopping...")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
