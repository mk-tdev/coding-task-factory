"""Mission control: a live, read-only view of the task factory on this machine.

Serves one page plus a JSON endpoint. Standard library only. Binds to 127.0.0.1;
reach it from a laptop through an SSH tunnel (see docs/cloud-runner.md):

  uv run python scripts/mission_control.py --root ~/innodata --port 8765

It never reads credentials (~/.codex, ~/.claude, environment) and never runs
commands that change state.

Demo modes:
  --public              redact home paths, e-mail addresses and token-like strings
                        (used by the password-protected live demo behind Caddy)
  --snapshot FILE.html  write one self-contained, redacted page and exit
                        (published on GitHub Pages as docs/mission-control.html)
"""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import time

ROOT = Path.cwd()
PUBLIC = False
HOURLY_USD = float(os.environ.get("MISSION_HOURLY_USD", "0.15"))
_cache = {}


def cached(key, seconds, producer):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < seconds:
        return hit[1]
    value = producer()
    _cache[key] = (time.time(), value)
    return value


def run(argv, timeout=8):
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return done.stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- host

def cpu_percent():
    def sample():
        fields = [int(x) for x in Path("/proc/stat").read_text().split("\n")[0].split()[1:]]
        return sum(fields), fields[3] + fields[4]
    try:
        total1, idle1 = sample()
        time.sleep(0.25)
        total2, idle2 = sample()
        return round(100 * (1 - (idle2 - idle1) / max(1, total2 - total1)), 1)
    except OSError:
        return None


def host():
    info = {"hostname": socket.gethostname(), "cpus": os.cpu_count(), "cpu_percent": cpu_percent()}
    try:
        info["load"] = [float(x) for x in Path("/proc/loadavg").read_text().split()[:3]]
        mem = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
        total = int(mem["MemTotal"].split()[0]) * 1024
        available = int(mem["MemAvailable"].split()[0]) * 1024
        info["memory"] = {"total": total, "used": total - available}
        info["uptime_hours"] = round(float(Path("/proc/uptime").read_text().split()[0]) / 3600, 2)
    except (OSError, KeyError, ValueError):
        pass
    usage = shutil.disk_usage("/")
    info["disk"] = {"total": usage.total, "used": usage.used}
    if "uptime_hours" in info:
        info["boot_cost_usd"] = round(info["uptime_hours"] * HOURLY_USD, 2)
    info["hourly_usd"] = HOURLY_USD
    return info


def containers():
    def produce():
        rows = []
        out = run(["docker", "ps", "--format", "{{json .}}"])
        for line in out.splitlines():
            try:
                item = json.loads(line)
            except ValueError:
                continue
            rows.append({"name": item.get("Names"), "image": item.get("Image"), "status": item.get("Status"),
                         "running_for": item.get("RunningFor")})
        stats = {}
        if rows:
            for line in run(["docker", "stats", "--no-stream", "--format", "{{json .}}"], timeout=12).splitlines():
                try:
                    item = json.loads(line)
                except ValueError:
                    continue
                stats[item.get("Name")] = {"cpu": item.get("CPUPerc"), "mem": item.get("MemUsage")}
        for row in rows:
            row.update(stats.get(row["name"], {}))
        images = len([l for l in run(["docker", "images", "-q"]).splitlines() if l.strip()])
        return {"running": rows, "images": images}
    return cached("containers", 6, produce)


PROCESS = re.compile(r"(task-factory|record_campaign|agent_study|extend_release|verify-package|harbor run|pytest|codex exec)")


def processes():
    rows = []
    for line in run(["ps", "-eo", "pid,etimes,pcpu,rss,args", "--sort=-pcpu"]).splitlines()[1:]:
        parts = line.split(None, 4)
        if len(parts) < 5 or not PROCESS.search(parts[4]) or "mission_control" in parts[4]:
            continue
        if re.match(r"(/usr/bin/)?(ba)?sh -l?c ", parts[4]):
            continue  # job wrappers; the real command is listed separately
        args = re.sub(r"(--(?:api-key|token)\S*\s+)\S+", r"\1***", parts[4])
        rows.append({"pid": int(parts[0]), "seconds": int(parts[1]), "cpu": float(parts[2]),
                     "rss": int(parts[3]) * 1024, "command": args[:260]})
    # Keep the outermost process of each pipeline readable: limit the list.
    return rows[:14]


# ---------------------------------------------------------------- factory state

def campaigns():
    rows = []
    for state_path in (ROOT / "artifacts").glob("*/state.json"):
        envelope = read_json(state_path)
        if not envelope or "state" not in envelope:
            continue
        state = envelope["state"]
        limits = (state.get("spec") or {}).get("limits") or {}
        manifest = read_json(state_path.parent / "manifest.json") or {}
        limits = limits or (manifest.get("spec") or manifest).get("limits") or {}
        tasks = [{"name": name, "status": task.get("status"), "attempts": len(task.get("attempts", [])),
                  "reason": (task.get("reason") or "")[:400]} for name, task in state.get("tasks", {}).items()]
        rows.append({"directory": state_path.parent.name, "name": state.get("name"), "status": state.get("status"),
                     "model_calls": len(state.get("calls", [])), "max_calls": limits.get("max_model_calls"),
                     "active_task": state.get("active_task"), "deadline_at": state.get("deadline_at"),
                     "harbor": (state.get("harbor") or {}).get("status"), "tasks": tasks,
                     "started_at": state.get("started_at"), "updated_at": state.get("updated_at"),
                     "calls_seq": [[c.get("task"), c.get("stage"), c.get("status")] for c in state.get("calls", [])],
                     "updated": state_path.stat().st_mtime})
    rows.sort(key=lambda r: r["updated"], reverse=True)
    return rows


def harbor_checks():
    rows = []
    for summary_path in (ROOT / "artifacts").glob("*/summary.json"):
        data = read_json(summary_path)
        if not isinstance(data, dict) or "checks" not in data or "nop" not in data.get("checks", {}):
            continue
        nop = (data["checks"].get("nop") or {}).get("rewards", {})
        oracle = (data["checks"].get("oracle") or {}).get("rewards", {})
        rows.append({"directory": summary_path.parent.name, "status": data.get("status"),
                     "version": data.get("harbor_version"), "tasks": len(data.get("tasks", [])),
                     "nop_ok": sum(v == 0.0 for v in nop.values()), "oracle_ok": sum(v == 1.0 for v in oracle.values()),
                     "updated": summary_path.stat().st_mtime})
    rows.sort(key=lambda r: r["updated"], reverse=True)
    return rows[:8]


def studies():
    rows = []
    for study_path in sorted((ROOT / "artifacts").glob("agent-study/*/study.json")):
        data = read_json(study_path)
        if not data:
            continue
        for task, row in data["summary"].items():
            rows.append({"study": study_path.parent.name, "agent": data["meta"]["agent"], "model": data["meta"]["model"],
                         "task": task.removeprefix("task-factory/"), **row})
    running = []
    for directory in (ROOT / "artifacts").glob("agent-study/*"):
        if directory.is_dir() and not (directory / "study.json").exists():
            running.append({"study": directory.name,
                            "rewards": len(list(directory.glob("jobs/**/verifier/reward.txt")))})
    return {"rows": rows, "running": running}


def release():
    data = read_json(ROOT / "submission/release/evidence/summary.json") or {}
    keys = ("final_observations", "fault_variants", "harbor_trials", "harbor_version", "base_commit",
            "extension_model_calls", "agent_study")
    out = {key: data.get(key) for key in keys}
    out["tasks"] = data.get("tasks", [])
    return out


def logs():
    files = sorted((p for p in (ROOT / "artifacts").glob("*.log") if p.is_file()),
                   key=lambda p: p.stat().st_mtime, reverse=True)[:8]
    rows = []
    for path in files:
        try:
            with path.open("rb") as handle:
                handle.seek(0, 2)
                size = handle.tell()
                handle.seek(max(0, size - 12000))
                text = handle.read().decode("utf-8", "replace")
        except OSError:
            continue
        lines = [l for l in text.splitlines() if l.strip()][-40:]
        rows.append({"name": path.name, "updated": path.stat().st_mtime, "lines": lines})
    return rows


def codex_status():
    def produce():
        # codex prints its login status on stderr, and "Not logged in" contains "logged in".
        try:
            done = subprocess.run(["codex", "login", "status"], capture_output=True, text=True, timeout=6)
            out = (done.stdout + done.stderr).strip()
        except (OSError, subprocess.TimeoutExpired):
            out = ""
        if not out:
            return {"installed": shutil.which("codex") is not None, "logged_in": False, "detail": "not logged in"}
        first = out.splitlines()[0]
        return {"installed": True, "logged_in": first.lower().startswith("logged in"), "detail": first[:120]}
    return cached("codex", 60, produce)


SECTIONS = {"host": host, "containers": containers, "processes": processes, "campaigns": campaigns,
            "harbor": harbor_checks, "studies": studies, "release": release, "logs": logs, "codex": codex_status}
EMPTY = {"host": {"cpus": 0, "disk": {"total": 1, "used": 0}}, "containers": {"running": [], "images": 0},
         "processes": [], "campaigns": [], "harbor": [], "studies": {"rows": [], "running": []},
         "release": {"tasks": []}, "logs": [], "codex": {"installed": False, "logged_in": False}}


_HOME = re.compile(r"/(?:home|Users)/[^/\s\"']+")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
_SECRET = re.compile(r"\b(?:sk-|ghp_|gho_|github_pat_|ya29\.|eyJ)[\w.-]{12,}")


def redact(value):
    """Public views: hide home directories, e-mail addresses and anything shaped like a token."""
    if isinstance(value, str):
        return _SECRET.sub("***", _EMAIL.sub("***@***", _HOME.sub("~", value)))
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, dict):
        return {key: redact(item) for key, item in value.items()}
    return value


def snapshot():
    """Each panel is collected independently so one unreadable file cannot blank the page."""
    out, errors = {"time": time.time(), "root": str(ROOT), "public": PUBLIC}, {}
    for name, producer in SECTIONS.items():
        try:
            out[name] = producer()
        except Exception as exc:  # noqa: BLE001 - surfaced in the page instead
            out[name] = EMPTY[name]
            errors[name] = f"{type(exc).__name__}: {exc}"[:300]
    out["errors"] = errors
    if PUBLIC:
        out["codex"] = {"installed": out["codex"].get("installed"), "logged_in": out["codex"].get("logged_in")}
        out = redact(out)
    return out


# ---------------------------------------------------------------- server

SCENE = Path(__file__).with_name("mission_control_scene.html")


def scene_page():
    """The cinematic 3D view; read per request so edits show up without a restart."""
    try:
        return SCENE.read_text()
    except OSError:
        return PAGE  # fall back to the classic board


VISIT_FILE = Path.home() / ".mission-control-last-visit"
_last_mark = 0.0


def mark_visit():
    """Record reviewer activity for the VM's idle-sleep check (throttled to one write per 20 s)."""
    global _last_mark
    now = time.time()
    if now - _last_mark >= 20:
        _last_mark = now
        try:
            VISIT_FILE.touch()
        except OSError:
            pass


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":  # the wake gate's readiness probe; not a visit
            body, content_type = b"ok", "text/plain"
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if PUBLIC:
            mark_visit()
        if self.path.startswith("/api/state"):
            # Public demo: everyone shares one snapshot every 3 s, so visitors cannot load the VM.
            state = cached("public-snapshot", 3, snapshot) if PUBLIC else snapshot()
            body = json.dumps(state).encode()
            content_type = "application/json"
        elif self.path in ("/", "/index.html"):
            body = scene_page().encode()
            content_type = "text/html; charset=utf-8"
        elif self.path in ("/classic", "/classic.html"):
            body = PAGE.encode()
            content_type = "text/html; charset=utf-8"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Factory Mission Control</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
/* Layout: status bar, vitals strip with sparklines, then a two-column board (work on the left, machine on the right). */
:root{
  --bg:#f6f7f9; --surface:#ffffff; --sunk:#eef0f4; --fg:#1b1f2a; --muted:#5b6475; --line:#dde1e8;
  --accent:#2f4bb3; --accent-soft:#e6eafb; --good:#1d7a4f; --good-bg:#e3f3ea; --bad:#b4372f; --bad-bg:#fbe7e5;
  --warn:#8a5a00; --warn-bg:#fbf0d9; --run:#2f4bb3; --run-bg:#e6eafb;
  --sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,"SFMono-Regular",Menlo,monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#12151c; --surface:#1a1e27; --sunk:#151921; --fg:#e6e9f0; --muted:#9aa3b5; --line:#2c3240;
  --accent:#8ea2ff; --accent-soft:#232b4a; --good:#5fd39a; --good-bg:#173528; --bad:#ff8a80; --bad-bg:#3d1f1d;
  --warn:#f0c060; --warn-bg:#3a2e14; --run:#8ea2ff; --run-bg:#232b4a; color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#12151c; --surface:#1a1e27; --sunk:#151921; --fg:#e6e9f0; --muted:#9aa3b5; --line:#2c3240;
  --accent:#8ea2ff; --accent-soft:#232b4a; --good:#5fd39a; --good-bg:#173528; --bad:#ff8a80; --bad-bg:#3d1f1d;
  --warn:#f0c060; --warn-bg:#3a2e14; --run:#8ea2ff; --run-bg:#232b4a; color-scheme:dark}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 var(--sans)}
.wrap{max-width:1360px;margin:0 auto;padding-block:20px 48px;
  padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));
  display:grid;gap:18px}
.wrap>*{min-width:0}
header{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px}
header h1{font-size:1.25rem;font-weight:600;margin:0;flex:1 1 auto}
.eyebrow{font:500 .72rem/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.live{display:inline-flex;align-items:center;gap:8px;font:500 .8rem var(--mono);color:var(--muted)}
.dot{width:9px;height:9px;border-radius:50%;background:var(--good);box-shadow:0 0 0 0 var(--good);animation:pulse 2s infinite}
.dot.stale{background:var(--bad);animation:none}
@keyframes pulse{0%{box-shadow:0 0 0 0 color-mix(in srgb,var(--good) 60%,transparent)}70%{box-shadow:0 0 0 8px transparent}100%{box-shadow:0 0 0 0 transparent}}
@media (prefers-reduced-motion: reduce){.dot{animation:none}}
button{font:500 .8rem var(--mono);color:var(--fg);background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:5px 10px;cursor:pointer}
button:hover{border-color:var(--accent)} button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.vitals{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.vital{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:12px 14px;display:grid;gap:2px;min-width:0}
.vital b{font:600 1.35rem/1.15 var(--sans);font-variant-numeric:tabular-nums}
.vital span{color:var(--muted);font-size:.8rem}
.vital svg{width:100%;height:34px;margin-top:6px;display:block}
.board{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:18px;align-items:start}
@media (max-width:980px){.board{grid-template-columns:minmax(0,1fr)}}
.col{display:grid;gap:18px;min-width:0}
section.panel{background:var(--surface);border:1px solid var(--line);border-radius:8px;min-width:0}
.panel>h2{margin:0;padding:12px 16px;border-bottom:1px solid var(--line);font-size:.95rem;font-weight:600;display:flex;gap:8px;align-items:baseline}
.panel>h2 small{font:400 .78rem var(--mono);color:var(--muted);margin-left:auto}
.pad{padding:14px 16px;display:grid;gap:12px}
.empty{color:var(--muted);padding:14px 16px}
.campaign{border:1px solid var(--line);border-radius:8px;padding:12px 14px;display:grid;gap:10px;background:var(--sunk)}
.campaign.active{border-color:var(--run)}
.crow{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:baseline}
.crow h3{margin:0;font-size:.95rem;font-weight:600;flex:1 1 220px;overflow-wrap:anywhere}
.meter{height:6px;background:var(--line);border-radius:999px;overflow:hidden}
.meter i{display:block;height:100%;background:var(--accent)}
.tasks{display:grid;gap:6px}
.task{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:10px;align-items:center}
.task code{overflow-wrap:anywhere}
.reason{grid-column:1/-1;color:var(--muted);font-size:.8rem;border-left:2px solid var(--line);padding-left:8px}
.pill{display:inline-block;padding:1px 8px;border-radius:999px;font:500 .74rem/1.65 var(--mono);white-space:nowrap}
.good{background:var(--good-bg);color:var(--good)} .bad{background:var(--bad-bg);color:var(--bad)}
.warn{background:var(--warn-bg);color:var(--warn)} .run{background:var(--run-bg);color:var(--run)}
.neutral{background:var(--sunk);color:var(--muted);border:1px solid var(--line)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:7px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{font:500 .7rem/1.2 var(--mono);letter-spacing:.05em;text-transform:uppercase;color:var(--muted);white-space:nowrap}
tr:last-child td{border-bottom:0}
td.num{text-align:right}
code,.mono{font-family:var(--mono);font-size:.84em}
.cmd{color:var(--muted);overflow-wrap:anywhere}
.logbar{display:flex;flex-wrap:wrap;gap:6px;padding:10px 16px;border-bottom:1px solid var(--line)}
.logbar button[aria-pressed="true"]{background:var(--accent-soft);border-color:var(--accent);color:var(--accent)}
pre.log{margin:0;padding:12px 16px;max-height:340px;overflow:auto;font:12px/1.55 var(--mono);color:var(--fg);background:var(--sunk);border-radius:0 0 8px 8px;white-space:pre-wrap;overflow-wrap:anywhere}
.kv{display:grid;grid-template-columns:auto 1fr;gap:4px 14px}
.kv dt{color:var(--muted)} .kv dd{margin:0;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
</style></head>
<body><div class="wrap">
<header>
  <div style="display:grid;gap:6px;flex:1 1 auto">
    <span class="eyebrow">Coding Task Factory · cloud runner</span>
    <h1 id="title">Mission control</h1>
  </div>
  <span class="live"><span class="dot" id="dot"></span><span id="updated">connecting…</span></span>
  <button id="pause" type="button" aria-pressed="false">Pause</button>
  <button id="theme" type="button">Theme</button>
</header>

<section id="errors" class="panel pad" hidden role="status"></section>
<section class="vitals" id="vitals" aria-label="Machine vitals"></section>

<div class="board">
  <div class="col">
    <section class="panel"><h2>Campaigns <small id="campaign-count"></small></h2><div class="pad" id="campaigns"></div></section>
    <section class="panel"><h2>Agent studies <small>Harbor · real coding agents</small></h2><div id="studies"></div></section>
    <section class="panel"><h2>Logs <small>latest artifacts/*.log</small></h2><div class="logbar" id="logbar"></div><pre class="log" id="log">No logs yet.</pre></section>
  </div>
  <div class="col">
    <section class="panel"><h2>Release <small>submission/release</small></h2><div id="release"></div></section>
    <section class="panel"><h2>Harbor checks <small>nop 0 · oracle 1</small></h2><div id="harbor"></div></section>
    <section class="panel"><h2>Processes <small>factory, Harbor, agents</small></h2><div id="procs"></div></section>
    <section class="panel"><h2>Containers <small id="images"></small></h2><div id="containers"></div></section>
  </div>
</div>
</div>
<script>
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const gb = b => (b / 1073741824).toFixed(1) + " GB";
const ago = t => { const s = Math.max(0, Date.now()/1000 - t); return s < 90 ? Math.round(s) + "s ago" : s < 5400 ? Math.round(s/60) + "m ago" : (s/3600).toFixed(1) + "h ago"; };
const dur = s => s < 90 ? s + "s" : s < 5400 ? Math.round(s/60) + "m" : (s/3600).toFixed(1) + "h";
const tone = st => ({accepted:"good",passed:"good",complete:"good",running:"run",planned:"neutral",
  rejected:"bad",failed:"bad",needs_review:"warn",incomplete:"warn",budget_exhausted:"bad"})[st] || "neutral";
const pill = (text, t) => `<span class="pill ${t}">${esc(text)}</span>`;
const history = {cpu: [], mem: [], load: []};
let paused = false, selectedLog = null, lastOk = 0;

function spark(values, max) {
  const w = 160, h = 34, n = 60;
  if (!values.length) return `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true"></svg>`;
  const pts = values.slice(-n).map((v, i, a) => [i * (w / Math.max(1, n - 1)), h - 2 - (Math.min(v, max) / max) * (h - 4)]);
  const line = pts.map(p => p.map(x => x.toFixed(1)).join(",")).join(" ");
  const last = pts[pts.length - 1];
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">
    <line x1="0" y1="${h-1}" x2="${w}" y2="${h-1}" stroke="var(--line)" stroke-width="1"/>
    <polygon points="0,${h} ${line} ${last[0].toFixed(1)},${h}" fill="var(--accent-soft)"/>
    <polyline points="${line}" fill="none" stroke="var(--accent)" stroke-width="1.5" vector-effect="non-scaling-stroke"/>
    <circle cx="${last[0]}" cy="${last[1]}" r="2.5" fill="var(--accent)"/></svg>`;
}

function vitals(s) {
  const h = s.host, mem = h.memory || {total: 1, used: 0}, disk = h.disk;
  const memPct = 100 * mem.used / mem.total;
  history.cpu.push(h.cpu_percent ?? 0); history.mem.push(memPct); history.load.push((h.load || [0])[0]);
  for (const k in history) if (history[k].length > 60) history[k].shift();
  const active = s.campaigns.filter(c => c.status === "running").length;
  const codex = s.codex.logged_in ? pill("logged in", "good") : pill(s.codex.installed ? "login needed" : "not installed", "bad");
  $("vitals").innerHTML = [
    `<div class="vital"><span>CPU · ${h.cpus} vCPU</span><b>${(h.cpu_percent ?? 0).toFixed(0)}%</b>${spark(history.cpu, 100)}</div>`,
    `<div class="vital"><span>Memory</span><b>${gb(mem.used)} <span>/ ${gb(mem.total)}</span></b>${spark(history.mem, 100)}</div>`,
    `<div class="vital"><span>Load (1m)</span><b>${(h.load || [0])[0].toFixed(2)}</b>${spark(history.load, Math.max(h.cpus, ...history.load))}</div>`,
    `<div class="vital"><span>Disk</span><b>${gb(disk.used)} <span>/ ${gb(disk.total)}</span></b><div class="meter" style="margin-top:14px"><i style="width:${(100*disk.used/disk.total).toFixed(1)}%"></i></div></div>`,
    `<div class="vital"><span>Work in flight</span><b>${active} <span>campaign${active===1?"":"s"}</span></b><span>${s.processes.length} factory processes · ${s.containers.running.length} containers</span></div>`,
    `<div class="vital"><span>Uptime · cost this boot</span><b>${dur(Math.round((h.uptime_hours||0)*3600))}</b><span>≈ $${(h.boot_cost_usd ?? 0).toFixed(2)} at $${h.hourly_usd}/h · Codex ${codex}</span></div>`
  ].join("");
}

function campaigns(s) {
  $("campaign-count").textContent = s.campaigns.length + " found";
  if (!s.campaigns.length) { $("campaigns").innerHTML = `<p class="empty">No campaigns yet. Start one with <code>task-factory campaign run</code>.</p>`; return; }
  $("campaigns").innerHTML = s.campaigns.slice(0, 8).map(c => {
    const pct = c.max_calls ? Math.min(100, 100 * c.model_calls / c.max_calls) : 0;
    const tasks = c.tasks.map(t => `<div class="task"><code>${esc(t.name)}</code>${pill(t.status, tone(t.status))}<span class="mono" style="color:var(--muted)">${t.attempts} att.</span>
      ${t.reason && t.status !== "accepted" ? `<div class="reason">${esc(t.reason)}</div>` : ""}</div>`).join("");
    return `<article class="campaign ${c.status === "running" ? "active" : ""}">
      <div class="crow"><h3>${esc(c.name)}</h3>${pill(c.status, tone(c.status))}${c.harbor ? pill("harbor " + c.harbor, tone(c.harbor)) : ""}<span class="mono" style="color:var(--muted)">${ago(c.updated)}</span></div>
      <div class="crow mono" style="color:var(--muted)"><span>${c.model_calls}${c.max_calls ? " / " + c.max_calls : ""} model calls</span>${c.active_task ? `<span>active: ${esc(c.active_task)}</span>` : ""}<span>artifacts/${esc(c.directory)}</span></div>
      ${c.max_calls ? `<div class="meter" role="img" aria-label="${c.model_calls} of ${c.max_calls} calls"><i style="width:${pct}%"></i></div>` : ""}
      <div class="tasks">${tasks}</div></article>`;
  }).join("");
}

function studies(s) {
  const st = s.studies;
  if (!st.rows.length && !st.running.length) { $("studies").innerHTML = `<p class="empty">No agent studies yet. Run <code>scripts/agent_study.py</code>.</p>`; return; }
  const running = st.running.map(r => `<tr><td>${esc(r.study)}</td><td colspan="2">${pill("running", "run")}</td><td class="num">${r.rewards} scored</td><td></td></tr>`).join("");
  $("studies").innerHTML = `<div class="scroll"><table><thead><tr><th>Study</th><th>Task</th><th>Solved</th><th>Mean reward</th><th>Model</th></tr></thead><tbody>${running}` +
    st.rows.map(r => `<tr><td>${esc(r.study)}</td><td><code>${esc(r.task)}</code></td><td>${pill(r.solved + "/" + r.scored, r.solved === r.scored && r.scored ? "good" : r.solved ? "warn" : "bad")}</td><td class="num">${r.mean_reward == null ? "—" : r.mean_reward.toFixed(2)}</td><td class="mono">${esc(r.agent)} · ${esc(r.model)}</td></tr>`).join("") +
    `</tbody></table></div>`;
}

function release(s) {
  const r = s.release;
  if (!r.tasks.length) { $("release").innerHTML = `<p class="empty">No release summary found.</p>`; return; }
  const study = r.agent_study ? `${r.agent_study.solved}/${r.agent_study.trials} solved (${esc(r.agent_study.model)})` : "—";
  $("release").innerHTML = `<div class="pad"><dl class="kv">
    <dt>Tasks</dt><dd><b>${r.tasks.length}</b></dd>
    <dt>Harbor</dt><dd>${esc(r.harbor_version)} · ${r.harbor_trials} trials</dd>
    <dt>Observations</dt><dd>${r.final_observations}</dd>
    <dt>Fault variants</dt><dd>${r.fault_variants} caught</dd>
    <dt>Agent study</dt><dd>${study}</dd>
    <dt>Base commit</dt><dd><code>${esc((r.base_commit || "").slice(0, 12))}</code></dd></dl>
    <div class="tasks">${r.tasks.map(t => `<div class="task"><code>${esc(t.task_id)}</code><span class="mono" style="color:var(--muted)">${t.fail_to_pass} F2P</span><span class="mono" style="color:var(--muted)">${t.pass_to_pass} P2P</span></div>`).join("")}</div></div>`;
}

function harbor(s) {
  if (!s.harbor.length) { $("harbor").innerHTML = `<p class="empty">No Harbor checks yet.</p>`; return; }
  $("harbor").innerHTML = `<div class="scroll"><table><thead><tr><th>Run</th><th>Status</th><th>nop</th><th>oracle</th><th>When</th></tr></thead><tbody>` +
    s.harbor.map(h => `<tr><td><code>${esc(h.directory)}</code></td><td>${pill(h.status, tone(h.status))}</td><td class="num">${h.nop_ok}/${h.tasks}</td><td class="num">${h.oracle_ok}/${h.tasks}</td><td class="mono">${ago(h.updated)}</td></tr>`).join("") + `</tbody></table></div>`;
}

function procs(s) {
  if (!s.processes.length) { $("procs").innerHTML = `<p class="empty">Idle. No factory, Harbor or agent processes running.</p>`; return; }
  $("procs").innerHTML = `<div class="scroll"><table><thead><tr><th>PID</th><th>Age</th><th>CPU</th><th>Command</th></tr></thead><tbody>` +
    s.processes.map(p => `<tr><td class="mono">${p.pid}</td><td class="mono">${dur(p.seconds)}</td><td class="num">${p.cpu.toFixed(0)}%</td><td class="cmd mono">${esc(p.command)}</td></tr>`).join("") + `</tbody></table></div>`;
}

function containers(s) {
  const c = s.containers;
  $("images").textContent = c.images + " images on disk";
  if (!c.running.length) { $("containers").innerHTML = `<p class="empty">No containers running.</p>`; return; }
  $("containers").innerHTML = `<div class="scroll"><table><thead><tr><th>Name</th><th>CPU</th><th>Memory</th><th>Up</th></tr></thead><tbody>` +
    c.running.map(r => `<tr><td class="mono cmd">${esc(r.name)}</td><td class="num">${esc(r.cpu || "—")}</td><td class="mono">${esc(r.mem || "—")}</td><td class="mono">${esc(r.running_for)}</td></tr>`).join("") + `</tbody></table></div>`;
}

function logs(s) {
  if (!s.logs.length) return;
  if (!selectedLog || !s.logs.find(l => l.name === selectedLog)) selectedLog = s.logs[0].name;
  $("logbar").innerHTML = s.logs.map(l => `<button type="button" data-log="${esc(l.name)}" aria-pressed="${l.name === selectedLog}">${esc(l.name.replace(/\.log$/, ""))} · ${ago(l.updated)}</button>`).join("");
  const pre = $("log"), atBottom = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 8;
  pre.textContent = s.logs.find(l => l.name === selectedLog).lines.join("\n");
  if (atBottom) pre.scrollTop = pre.scrollHeight;
}

$("logbar").addEventListener("click", e => { const b = e.target.closest("button[data-log]"); if (b) { selectedLog = b.dataset.log; tick(true); } });
$("pause").addEventListener("click", e => { paused = !paused; e.target.textContent = paused ? "Resume" : "Pause"; e.target.setAttribute("aria-pressed", paused); });
$("theme").addEventListener("click", () => {
  const root = document.documentElement, dark = matchMedia("(prefers-color-scheme: dark)").matches;
  const cur = root.dataset.theme || (dark ? "dark" : "light");
  root.dataset.theme = cur === "dark" ? "light" : "dark";
  try { localStorage.setItem("mc-theme", root.dataset.theme); } catch (_) {}
});
try { const t = localStorage.getItem("mc-theme"); if (t) document.documentElement.dataset.theme = t; } catch (_) {}

async function tick(force) {
  if (paused && !force) return;
  try {
    const s = window.MC_SNAPSHOT || await (await fetch("api/state", {cache: "no-store"})).json();
    lastOk = Date.now();
    $("title").textContent = "Mission control · " + s.host.hostname;
    vitals(s); campaigns(s); studies(s); release(s); harbor(s); procs(s); containers(s); logs(s);
    const errs = Object.entries(s.errors || {});
    $("errors").hidden = !errs.length;
    $("errors").innerHTML = errs.map(([k, v]) => `<div>${pill(k, "bad")} <span class="mono">${esc(v)}</span></div>`).join("");
  } catch (e) { /* the stale indicator below reports it */ }
  const stale = Date.now() - lastOk > 15000;
  $("dot").classList.toggle("stale", stale);
  $("updated").textContent = lastOk ? (stale ? "connection lost · last " : "live · ") + new Date(lastOk).toLocaleTimeString() : "connecting…";
}
if (window.MC_SNAPSHOT) {
  tick(true).then(() => {
    $("dot").classList.add("stale"); $("pause").hidden = true;
    $("updated").textContent = "snapshot · " + new Date(window.MC_SNAPSHOT.time * 1000).toLocaleString();
  });
} else { tick(true); setInterval(tick, 5000); }
</script></body></html>
"""


def main():
    global ROOT, PUBLIC
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--public", action="store_true", help="redact paths, e-mail addresses and tokens")
    parser.add_argument("--snapshot", type=Path, help="write a static, redacted page to this file and exit")
    args = parser.parse_args()
    ROOT = args.root.expanduser().resolve()
    PUBLIC = args.public or bool(args.snapshot)
    if args.snapshot:
        data = json.dumps(snapshot()).replace("</", "<\\/")
        inject = f"<script>window.MC_SNAPSHOT = {data};</script>\n<script"
        classic = args.snapshot.with_name(args.snapshot.stem + "-classic" + args.snapshot.suffix)
        args.snapshot.write_text(scene_page().replace("<script", inject, 1))
        classic.write_text(PAGE.replace("<script", inject, 1))
        print(f"wrote {args.snapshot} and {classic}")
        return
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"mission control on http://{args.host}:{args.port} for {ROOT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
