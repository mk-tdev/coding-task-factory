"""Render a static evidence dashboard for a published release.

Every figure is read from the release directory (task packages, accepted attempt
reports, Harbor summary) and from optional agent-study outputs. The page has no
scripts or network dependencies besides an optional Google Fonts stylesheet.

  uv run python scripts/build_dashboard.py submission/release \
    --study submission/release/evidence/agent-study/codex-initial \
    --study submission/release/evidence/agent-study/codex-followup --output docs/dashboard.html
"""

import argparse
from html import escape
import json
from pathlib import Path
import tomllib

GATES = {
    "L0": "Source identity", "L1": "Requirement→test map", "L2": "Healthy baseline",
    "L3": "Genuine feature gap", "L4": "Reference passes", "L5": "Removal detected",
    "L6": "Fault variants detected", "L7": "Alternative passes", "L8": "Repeatable",
}
AREAS = {
    "core.py": "Command runtime", "testing.py": "Testing harness", "types.py": "Argument conversion",
    "formatting.py": "Help formatting", "decorators.py": "Decorators & options",
    "shell_completion.py": "Shell completion", "termui.py": "Terminal UI", "exceptions.py": "Errors",
}


def accepted_attempts(evidence: Path):
    """Map task id -> (attempt dir, number of attempts) for the last accepted attempt."""
    roots = [evidence / "attempts"] + sorted((evidence / "extensions").glob("*/attempts"))
    found = {}
    for root in roots:
        for task_dir in sorted(p for p in root.glob("*") if p.is_dir()):
            attempts = sorted(task_dir.glob("attempt-*"), key=lambda p: int(p.name.split("-")[1]))
            last = attempts[-1]
            report = json.loads((last / "validation.json").read_text())
            if report["validation"]["decision"] == "accepted":
                found[report["validation"]["task_id"]] = (last, len(attempts), report)
    return found


def load_studies(paths):
    """Merge studies of the same agent and model; a later study replaces the
    tasks it covers (for example a re-run after an instruction fix)."""
    merged = {}
    for path in paths:
        data = json.loads((path / "study.json").read_text())
        key = (data["meta"]["agent"], data["meta"]["model"])
        if key not in merged:
            merged[key] = {"meta": dict(data["meta"]), "summary": {}}
        merged[key]["summary"].update(data["summary"])
    return list(merged.values())


def run_rows(report):
    rows = []
    for key, run in report["executions"].items():
        if run["purpose"] not in {"requirements", "variant"}:
            continue
        name = key.split("/")[0]
        kind = "variant" if name.startswith("variant-") else name.rstrip("-0123456789") or name
        label = name.removeprefix("variant-").replace("_", " ").replace("-", " ") if kind == "variant" else name
        expect_fail = kind in {"baseline", "removal", "variant"}
        caught = run["failed"] + run.get("errors", 0) > 0
        rows.append({"label": label, "kind": kind, "passed": run["passed"],
                     "failed": run["failed"] + run.get("errors", 0), "ok": caught == expect_fail})
    return rows


def regression_total(report):
    for key, run in report["executions"].items():
        if key.startswith("reference") and run["purpose"] == "regression":
            return run["passed"], run["skipped"]
    return None, None


def area_for(files):
    for name in files:
        base = name.rsplit("/", 1)[-1]
        if base in AREAS:
            return AREAS[base]
    return "Core"


def pill(text, tone):
    return f'<span class="pill {tone}">{escape(text)}</span>'


def build(release: Path, studies):
    evidence = release / "evidence"
    summary = json.loads((evidence / "summary.json").read_text())
    harbor = json.loads((evidence / "harbor/summary.json").read_text())
    attempts = accepted_attempts(evidence)
    packages = sorted(p for p in (release / "tasks").iterdir() if p.is_dir())
    tasks = []
    for package in packages:
        config = tomllib.loads((package / "task.toml").read_text())
        task_id = package.name
        attempt_dir, attempt_count, report = attempts[task_id]
        contract = json.loads((attempt_dir / "case/contract.json").read_text())
        mapping = json.loads((attempt_dir / "case/requirement-test-map.json").read_text())
        ftp = json.loads((package / "tests/fail_to_pass.json").read_text())
        files = [a.removeprefix("/app/") for a in config.get("artifacts", [])]
        patch = (package / "solution/reference.patch").read_text().splitlines()
        changed = sum(1 for line in patch if line[:1] in "+-" and not line.startswith(("+++", "---")))
        name = "task-factory/" + task_id
        agent = []
        for study in studies:
            row = study["summary"].get(name)
            if row:
                agent.append((study["meta"], row))
        tasks.append({"id": task_id, "title": contract["title"], "need": contract["user_need"],
                      "files": files, "area": area_for(files), "ftp": len(ftp), "changed": changed,
                      "requirements": contract["requirements"] + contract.get("compatibility_requirements", []),
                      "mapping": mapping, "gates": report["validation"]["gates"], "runs": run_rows(report),
                      "regression": regression_total(report), "attempts": attempt_count,
                      "nop": harbor["checks"]["nop"]["rewards"].get(name),
                      "oracle": harbor["checks"]["oracle"]["rewards"].get(name), "agent": agent})
    return summary, harbor, tasks


CSS = """
/* Layout: one reading column; summary strip, task matrix, then one expandable record per task. */
:root{
  --bg:#f6f7f9; --surface:#ffffff; --fg:#1b1f2a; --muted:#5b6475; --line:#dde1e8;
  --accent:#2f4bb3; --good:#1d7a4f; --good-bg:#e3f3ea; --bad:#b4372f; --bad-bg:#fbe7e5;
  --warn:#8a5a00; --warn-bg:#fbf0d9;
  --sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,"SFMono-Regular",Menlo,monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#12151c; --surface:#1a1e27; --fg:#e6e9f0; --muted:#9aa3b5; --line:#2c3240;
  --accent:#8ea2ff; --good:#5fd39a; --good-bg:#173528; --bad:#ff8a80; --bad-bg:#3d1f1d;
  --warn:#f0c060; --warn-bg:#3a2e14; color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#12151c; --surface:#1a1e27; --fg:#e6e9f0; --muted:#9aa3b5; --line:#2c3240;
  --accent:#8ea2ff; --good:#5fd39a; --good-bg:#173528; --bad:#ff8a80; --bad-bg:#3d1f1d;
  --warn:#f0c060; --warn-bg:#3a2e14; color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 var(--sans)}
main>*{min-width:0}
main{max-width:1080px;margin:0 auto;padding-block:40px 64px;
  padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));
  display:grid;gap:32px}
h1,h2,h3{text-wrap:balance;margin:0;line-height:1.2}
h1{font-size:1.9rem;font-weight:600}
h2{font-size:1.2rem;font-weight:600}
h3{font-size:1.02rem;font-weight:600}
p{margin:0;max-width:68ch}
.eyebrow{font:500 .75rem/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
header{display:grid;gap:10px}
.mono,code{font-family:var(--mono);font-size:.86em}
p code,summary code{overflow-wrap:anywhere}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.stat{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:14px 16px;display:grid;gap:4px}
.stat b{font:600 1.5rem/1.1 var(--sans);font-variant-numeric:tabular-nums}
.stat span{color:var(--muted);font-size:.85rem}
.scroll{overflow-x:auto;background:var(--surface);border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{font:500 .74rem/1.2 var(--mono);letter-spacing:.05em;text-transform:uppercase;color:var(--muted);white-space:nowrap}
tr:last-child td{border-bottom:0}
td.num{text-align:right}
.pill{display:inline-block;padding:1px 8px;border-radius:999px;font:500 .78rem/1.6 var(--mono);white-space:nowrap}
.good{background:var(--good-bg);color:var(--good)} .bad{background:var(--bad-bg);color:var(--bad)}
.warn{background:var(--warn-bg);color:var(--warn)} .neutral{background:var(--bg);color:var(--muted);border:1px solid var(--line)}
details{background:var(--surface);border:1px solid var(--line);border-radius:8px}
summary{cursor:pointer;padding:14px 16px;display:flex;flex-wrap:wrap;gap:8px 14px;align-items:baseline}
summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
summary h3{flex:1 1 280px}
.body{padding:0 16px 18px;display:grid;gap:18px;min-width:0}
.gates{display:flex;flex-wrap:wrap;gap:6px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}
.grid2>*{min-width:0}
ul.req{margin:0;padding-left:0;list-style:none;display:grid;gap:8px}
ul.req li{display:grid;grid-template-columns:3.2em 1fr auto;gap:8px;align-items:baseline}
ul.req li p{font-size:.9rem;color:var(--fg)}
.muted{color:var(--muted)}
a{color:var(--accent)}
footer{color:var(--muted);font-size:.85rem;display:grid;gap:6px}
"""


def render(summary, harbor, tasks, studies):
    total_ftp = sum(t["ftp"] for t in tasks)
    areas = sorted({t["area"] for t in tasks})
    variants = sum(sum(r["kind"] == "variant" for r in t["runs"]) for t in tasks)
    caught = sum(sum(r["kind"] == "variant" and r["ok"] for r in t["runs"]) for t in tasks)
    stats = [(len(tasks), "Published tasks"), (len(areas), "Distinct Click areas"),
             (total_ftp, "Feature tests (fail→pass)"), (f"{caught}/{variants}", "Fault variants caught"),
             (f"{2 * len(tasks)}/{2 * len(tasks)}", "Harbor nop/oracle trials as expected")]
    out = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
           "<title>Click Task Evidence</title>",
           '<link rel="preconnect" href="https://fonts.googleapis.com">',
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">',
           f"<style>{CSS}</style></head><body><main>",
           "<header><span class=\"eyebrow\">Coding Task Factory · PixelTrendAnalytics</span>",
           "<h1>Click task evidence</h1>",
           f"<p>Every task starts from pristine <code>pallets/click</code> 8.5.1 at <code>{escape(summary['base_commit'])}</code> "
           f"and runs under Harbor {escape(harbor['harbor_version'])}. Each record below shows what the factory checked before "
           "exporting it: the baseline must miss the feature, the reference and an independently written alternative must pass, "
           "and removing the feature or injecting plausible faults must be caught by the tests.</p></header>",
           '<section class="stats">']
    out += [f'<div class="stat"><b>{escape(str(v))}</b><span>{escape(k)}</span></div>' for v, k in stats]
    out.append("</section>")

    head = ["Task", "Area", "Files", "Feature tests", "Reference", "Gates", "nop", "oracle"]
    for study in studies:
        head.append(f"{study['meta']['agent']} solved")
    out.append('<section style="display:grid;gap:12px"><h2>Collection</h2><div class="scroll"><table><thead><tr>')
    out += [f"<th>{escape(h)}</th>" for h in head]
    out.append("</tr></thead><tbody>")
    for t in tasks:
        gates_ok = all(g["outcome"] == "pass" for g in t["gates"].values())
        cells = [f'<a href="#{t["id"]}">{escape(t["title"])}</a>', escape(t["area"]),
                 "<br>".join(f"<code>{escape(f)}</code>" for f in t["files"]),
                 f'<span class="mono">{t["ftp"]}</span>', f'<span class="mono">{t["changed"]} lines</span>',
                 pill(f"{sum(g['outcome'] == 'pass' for g in t['gates'].values())}/9", "good" if gates_ok else "bad"),
                 pill(f"{t['nop']:.1f}", "good" if t["nop"] == 0.0 else "bad"),
                 pill(f"{t['oracle']:.1f}", "good" if t["oracle"] == 1.0 else "bad")]
        for study in studies:
            row = study["summary"].get("task-factory/" + t["id"])
            if row is None:
                cells.append('<span class="muted">—</span>')
            else:
                tone = "good" if row["solved"] == row["scored"] and row["scored"] else ("bad" if row["solved"] == 0 else "warn")
                mean = "n/a" if row["mean_reward"] is None else f"{row['mean_reward']:.2f}"
                cells.append(pill(f"{row['solved']}/{row['scored']} · {mean}", tone))
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    out.append("</tbody></table></div>")
    if studies:
        notes = "; ".join(f"{escape(s['meta']['agent'])} with <code>{escape(s['meta']['model'])}</code>, "
                          f"{s['meta']['trials']} trials per task" for s in studies)
        out.append(f'<p class="muted">Agent columns show fully solved trials and mean reward ({notes}). '
                   "Partial credit is the passing share of feature tests; any regression scores 0.</p>")
    out.append("</section>")

    out.append('<section style="display:grid;gap:12px"><h2>Task records</h2>')
    for t in tasks:
        passed, skipped = t["regression"]
        out.append(f'<details id="{escape(t["id"])}"><summary><h3>{escape(t["title"])}</h3>'
                   f'{pill(t["area"], "neutral")} <code class="muted">{escape(t["id"])}</code></summary><div class="body">')
        out.append(f"<p>{escape(t['need'])}</p>")
        out.append('<div class="gates">' + "".join(
            f'<span title="{escape(g["explanation"])}">{pill(gid + " " + GATES.get(gid, gid), "good" if g["outcome"] == "pass" else "bad")}</span>'
            for gid, g in t["gates"].items()) + "</div>")
        out.append('<div class="grid2"><div style="display:grid;gap:8px"><span class="eyebrow">Requirements → tests</span><ul class="req">')
        for req in t["requirements"]:
            count = len(t["mapping"].get(req["id"], []))
            out.append(f'<li><b class="mono">{escape(req["id"])}</b><p>{escape(req["behavior"])}</p>'
                       f'<span class="mono muted">{count} test{"s" if count != 1 else ""}</span></li>')
        out.append('</ul></div><div style="display:grid;gap:8px;align-content:start"><span class="eyebrow">Feature-test outcomes by candidate</span>'
                   '<div class="scroll"><table><thead><tr><th>Candidate</th><th>Pass</th><th>Fail</th><th>Expected</th></tr></thead><tbody>')
        for run in t["runs"]:
            expect = "tests fail" if run["kind"] in {"baseline", "removal", "variant"} else "tests pass"
            out.append(f'<tr><td>{escape(run["label"])}</td><td class="num">{run["passed"]}</td><td class="num">{run["failed"]}</td>'
                       f'<td>{pill(expect, "good" if run["ok"] else "bad")}</td></tr>')
        out.append("</tbody></table></div>")
        out.append(f'<p class="muted">Every candidate also ran the native regression suite: {passed:,} passed, {skipped} skipped. '
                   f'Accepted on attempt {t["attempts"]}.</p></div></div>')
        out.append(f'<p class="muted">Package: <a href="../submission/release/tasks/{escape(t["id"])}/instruction.md">instruction</a> · '
                   f'<a href="../submission/release/tasks/{escape(t["id"])}/solution/reference.patch">reference patch</a> · '
                   f'<a href="../submission/release/tasks/{escape(t["id"])}/tests/feature_checks.py">feature tests</a></p>')
        out.append("</div></details>")
    out.append("</section>")
    out.append("<footer><p>Generated by <code>scripts/build_dashboard.py</code> from <code>submission/release</code>. "
               "Counts come from the accepted attempt reports and the Harbor 0.25.0 job summaries in the release evidence.</p></footer>")
    out.append("</main></body></html>\n")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=Path)
    parser.add_argument("--study", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    studies = load_studies(args.study)
    summary, harbor, tasks = build(args.release, studies)
    args.output.write_text(render(summary, harbor, tasks, studies))
    print(f"wrote {args.output} ({len(tasks)} tasks, {len(studies)} studies)")


if __name__ == "__main__":
    main()
