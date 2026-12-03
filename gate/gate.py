"""Wake gate for the cloud runner, deployed on Cloud Run.

Every request lands here first. While the VM sleeps, browsers get a terminal-style
"waking the runner" page; its script asks the gate to start the VM, then polls until
mission control answers. Once the runner is ready, the gate proxies everything to it,
so reviewers only ever see the gate's domain.

Starting the VM needs a browser running the wake page's script (POST /__gate/wake),
so crawlers that fetch the page do not wake anything. The VM puts itself back to sleep
after a quiet spell (see scripts/cloud.sh install-idle).

Standard library only. Credentials come from the Cloud Run metadata server; the
service account may only get and start this one instance.
"""

import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

PROJECT = os.environ["GATE_PROJECT"]
ZONE = os.environ["GATE_ZONE"]
INSTANCE = os.environ["GATE_INSTANCE"]
UPSTREAM = urllib.parse.urlsplit(os.environ["GATE_UPSTREAM"])  # e.g. https://35-197-130-139.sslip.io
SNAPSHOT_URL = os.environ.get("GATE_SNAPSHOT_URL", "")
WAKE_PAGE = (Path(__file__).with_name("wake.html")).read_text()
COMPUTE = f"https://compute.googleapis.com/compute/v1/projects/{PROJECT}/zones/{ZONE}/instances/{INSTANCE}"
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer",
       "transfer-encoding", "upgrade", "host", "content-length"}

_lock = threading.Lock()
_cache = {}
_token = {"value": "", "expires": 0.0}
_last_start = 0.0


def cached(key, seconds, producer):
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < seconds:
            return hit[1]
    value = producer()
    with _lock:
        _cache[key] = (time.time(), value)
    return value


def forget(*keys):
    with _lock:
        for key in keys:
            _cache.pop(key, None)


def token():
    if time.time() < _token["expires"] - 60:
        return _token["value"]
    request = urllib.request.Request(
        "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token",
        headers={"Metadata-Flavor": "Google"})
    with urllib.request.urlopen(request, timeout=5) as response:
        data = json.load(response)
    _token.update(value=data["access_token"], expires=time.time() + data["expires_in"])
    return _token["value"]


def compute(method, suffix=""):
    request = urllib.request.Request(COMPUTE + suffix, method=method, data=b"" if method == "POST" else None,
                                     headers={"Authorization": "Bearer " + token()})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)


def vm_status():
    def produce():
        try:
            return compute("GET").get("status", "UNKNOWN")
        except (urllib.error.URLError, OSError, ValueError):
            return "UNKNOWN"
    return cached("vm", 3, produce)


def app_ready():
    """Mission control answers /healthz (which does not count as a visit)."""
    if vm_status() != "RUNNING":
        return False
    def produce():
        try:
            connection = upstream_connection(timeout=4)
            connection.request("GET", "/healthz", headers={"Host": UPSTREAM.netloc})
            ok = connection.getresponse().status == 200
            connection.close()
            return ok
        except (OSError, http.client.HTTPException):
            return False
    # Remember "ready" a little longer than "not ready" so page loads stay snappy.
    hit = _cache.get("ready")
    if hit and hit[1] and time.time() - hit[0] < 10:
        return True
    return cached("ready", 2, produce)


def wake():
    global _last_start
    status = vm_status()
    if status in ("TERMINATED", "STOPPED", "SUSPENDED") and time.time() - _last_start > 20:
        _last_start = time.time()
        try:
            compute("POST", "/resume" if status == "SUSPENDED" else "/start")
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return {"vm": status, "action": "error", "detail": str(exc)[:200]}
        forget("vm", "ready")
        return {"vm": status, "action": "starting"}
    return {"vm": status, "action": "none"}


def upstream_connection(timeout=30):
    cls = http.client.HTTPSConnection if UPSTREAM.scheme == "https" else http.client.HTTPConnection
    return cls(UPSTREAM.hostname, UPSTREAM.port, timeout=timeout)


class Gate(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def send_body(self, code, body, content_type, extra=()):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for name, value in extra:
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def handle_any(self):
        path = self.path.split("?", 1)[0]
        if path == "/__gate/status":
            status = vm_status()
            return self.send_body(200, json.dumps({"vm": status, "ready": app_ready()}), "application/json")
        if path == "/__gate/wake":
            if self.command != "POST":
                return self.send_body(405, "POST only", "text/plain", [("Allow", "POST")])
            return self.send_body(202, json.dumps(wake()), "application/json")
        if path == "/__gate/healthz":
            return self.send_body(200, "ok", "text/plain")
        if app_ready():
            return self.proxy()
        if self.command in ("GET", "HEAD") and "json" not in self.headers.get("Accept", ""):
            page = WAKE_PAGE.replace("__SNAPSHOT_URL__", SNAPSHOT_URL)
            return self.send_body(503, page, "text/html; charset=utf-8", [("Retry-After", "30")])
        return self.send_body(503, json.dumps({"error": "runner asleep", "vm": vm_status()}),
                              "application/json", [("Retry-After", "30")])

    def proxy(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        headers["Host"] = UPSTREAM.netloc
        headers["X-Forwarded-Host"] = self.headers.get("Host", "")
        try:
            connection = upstream_connection()
            connection.request(self.command, self.path, body=body, headers=headers)
            response = connection.getresponse()
            data = response.read()
            connection.close()
        except (OSError, http.client.HTTPException):
            forget("vm", "ready")
            return self.send_body(502, json.dumps({"error": "runner unreachable"}), "application/json")
        self.send_response(response.status)
        for name, value in response.getheaders():
            if name.lower() not in HOP:
                self.send_header(name, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    do_GET = do_POST = do_HEAD = handle_any

    def log_message(self, fmt, *args):
        if not self.path.startswith("/__gate/status"):
            super().log_message(fmt, *args)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Gate).serve_forever()
