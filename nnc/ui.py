"""A local dashboard of the designs (`nnc ui`): drop a specification and an RTL, run, read the results.

    nnc ui                    # http://127.0.0.1:8765, opens the browser

Home page: every design of designs/ with its numbers (tests, checks, coverage, formal, mutation, gates, last run),
the folders of inbox/ that have not run yet, and a form that uploads a specification, the standards it refers to
and the RTL into inbox/<name>/ (the layout of nnc/autorun.py). A design page shows the run going on (steps,
state, the end of the log, refreshed every few seconds), the gates, the numbers, the reports of work/ rendered
from their Markdown, and a button that starts `nnc run <name>` in a separate process.

Only the standard library; one page per request, no script. By default the server listens on 127.0.0.1 and
answers only requests addressed to it by that name (a page of another site cannot post to it). With
`--host 0.0.0.0` (in a container, in Codespaces) it answers any host name, but only with the access token printed at
start: `?token=...` once, then a cookie that browsers send to this site only (SameSite=Strict), so a page of
another site cannot use it. It runs nothing but `nnc run` on an inbox folder: the committed designs are shown,
never re-run from here.
"""
from __future__ import annotations

import email.parser
import hmac
import email.policy
import html
import json
import math
import os
import posixpath
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from nnc import __version__, autorun, costmodel, flow, readable
from nnc.project import Design, ProjectError
from nnc.tools import find_claude

MAX_UPLOAD = 256 * 1024 * 1024
LOG_TAIL = 160
TEXT_EXT = (".md", ".json", ".log", ".txt", ".sv", ".v", ".svh", ".vh", ".f", ".py", ".tsv", ".csv", ".sby", ".yml",
            ".yaml", ".info", ".mk", ".vcd")
REPORTS = (("report.md", "Report"), ("review_packet.md", "Review packet"), ("rules.md", "Rules (G1)"),
           ("contract.md", "Contract (G2)"), ("triage.md", "Triage"), ("coverage.md", "Coverage"),
           ("formal.md", "Formal"), ("unr.md", "Unreachable points"), ("cdc.md", "Clock domain crossings"),
           ("intake.md", "Intake"), ("mutation.md", "Mutation"), ("rtl_gen.md", "Generated RTL"))
STATE_LABEL = {"running": "running", "done": "done", "stopped_at_gate": "waiting for a review",
               "stopped_budget": "stopped: cost cap", "budget": "cost cap", "needs_input": "needs input",
               "failed": "failed", "interrupted": "interrupted", "queued": "queued", "waiting": "waiting"}


# ------------------------------------------------------------------------------------------ Markdown
def _esc(s) -> str:
    return html.escape(s if isinstance(s, str) else str(s), quote=True)


def _inline(text: str, link) -> str:
    codes: list[str] = []

    def keep(m):
        codes.append(f"<code>{_esc(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"
    t = re.sub(r"`([^`]+)`", keep, text)
    t = _esc(t)

    def a(m):
        label, url = m.group(1), html.unescape(m.group(2))
        href = link(url)
        return f'<a href="{_esc(href)}">{label}</a>' if href else label
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", a, t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<em>\1</em>", t)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], t)


_LIST = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def _cells(row: str) -> list[str]:
    row = row.strip()
    row = row[1:] if row.startswith("|") else row
    row = row[:-1] if row.endswith("|") and not row.endswith("\\|") else row
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", row)]


def md_to_html(text: str, link=lambda url: url) -> str:
    """The Markdown the flow writes (headings, paragraphs, lists, tables, code, quotes) as HTML. `link` maps a
    link target to an href, or to None to show the label without a link."""
    lines = text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    para: list[str] = []

    def flush():
        if para:
            out.append("<p>" + _inline(" ".join(para), link) + "</p>")
            para.clear()
    i = 0
    while i < len(lines):
        ln, s = lines[i], lines[i].strip()
        if s.startswith("```"):
            flush()
            j, buf = i + 1, []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                buf.append(lines[j])
                j += 1
            out.append("<pre><code>" + _esc("\n".join(buf)) + "</code></pre>")
            i = j + 1
            continue
        if s.startswith("<!--"):
            flush()
            while i < len(lines) and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", ln)
        if m:
            flush()
            n = len(m.group(1))
            out.append(f"<h{n}>{_inline(m.group(2), link)}</h{n}>")
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            flush()
            head = _cells(s)
            align = ["right" if c.endswith(":") and not c.startswith(":") else "" for c in _cells(lines[i + 1])]
            rows = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_cells(lines[i]))
                i += 1

            def td(tag, c, k):
                al = f' class="r"' if k < len(align) and align[k] else ""
                return f"<{tag}{al}>{_inline(c, link)}</{tag}>"
            out.append('<div class="tw"><table><thead><tr>' + "".join(td("th", c, k) for k, c in enumerate(head))
                       + "</tr></thead><tbody>" + "".join("<tr>" + "".join(td("td", c, k) for k, c in enumerate(r))
                                                          + "</tr>" for r in rows) + "</tbody></table></div>")
            continue
        if _LIST.match(ln):
            flush()
            items = []
            while i < len(lines):
                m = _LIST.match(lines[i])
                if m:
                    items.append([len(m.group(1).replace("\t", "    ")), m.group(2)[0].isdigit(), m.group(3)])
                elif lines[i].strip() and lines[i][:1] in (" ", "\t") and items:
                    items[-1][2] += " " + lines[i].strip()
                elif not lines[i].strip() and i + 1 < len(lines) and _LIST.match(lines[i + 1]) \
                        and lines[i + 1][:1] in (" ", "\t"):
                    pass
                else:
                    break
                i += 1
            stack: list[tuple[int, str]] = []
            for ind, ordered, txt in items:
                tag = "ol" if ordered else "ul"
                while stack and ind < stack[-1][0]:
                    out.append(f"</li></{stack.pop()[1]}>")
                if stack and ind == stack[-1][0]:
                    out.append("</li>")
                else:
                    out.append(f"<{tag}>")
                    stack.append((ind, tag))
                out.append("<li>" + _inline(txt, link))
            while stack:
                out.append(f"</li></{stack.pop()[1]}>")
            continue
        if s.startswith(">"):
            flush()
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote>" + md_to_html("\n".join(buf), link) + "</blockquote>")
            continue
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
            flush()
            out.append("<hr>")
            i += 1
            continue
        if not s:
            flush()
        else:
            para.append(s)
        i += 1
    flush()
    return "\n".join(out)


# ------------------------------------------------------------------------------------------ data
def _read(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
    except ValueError:
        return None


def numbers(root: Path) -> dict:
    """The numbers of one workspace, from its files (as nnc/summary.py reads them)."""
    w = root / "work"
    res, rep, fm, mu = _read(w / "results.json"), _read(w / "report.json"), _read(w / "formal.json"), \
        _read(w / "mutation.json")
    out: dict = {}
    if res:
        st = [t.get("status") for t in res.get("tests") or []]
        out["tests"] = (st.count("pass"), len(st))
        cov = res.get("coverage") or {}
        out["coverage"] = {k: v.get("percent") for k, v in (cov.get("metrics") or {}).items()
                           if isinstance(v, dict) and v.get("percent") is not None}
        out["unreviewed"] = res.get("unreviewed_gates") or []
    if rep:
        by = (rep.get("checks") or {}).get("by_status") or {}
        out["checks"] = (by.get("PASS", 0), sum(by.values()), by)
    if fm:
        out["formal"] = fm.get("by_status") or {}
    if mu:
        out["mutation"] = (mu.get("score"), mu.get("killed"), (mu.get("killed") or 0) + (mu.get("survived") or 0))
    try:
        out["gates"] = [(s.gate, s.state, s.detail) for s in Design.open(root).status()]
    except (ProjectError, OSError, ValueError, KeyError):
        out["gates"] = []
    return out


# ------------------------------------------------------------------------------------------ server state
class Dashboard:
    def __init__(self, root: Path, inbox: Path, cwd: Path | None = None, parallel: int = 1):
        self.root, self.inbox = Path(root), Path(inbox)
        self.cwd = Path(cwd or os.getcwd())
        self.procs: dict[str, subprocess.Popen] = {}
        self.queue: list[dict] = []          # runs waiting for a slot (ROADMAP 26.4), in order
        self.parallel = max(1, int(parallel))
        self.lock = threading.RLock()

    def designs(self) -> list[str]:
        if not self.root.is_dir():
            return []
        return sorted(p.name for p in self.root.iterdir() if (p / "nnc_state.json").is_file())

    def running(self, name: str) -> bool:
        p = self.procs.get(name)
        return p is not None and p.poll() is None

    def record(self, name: str) -> dict | None:
        """work/run.json (or the inbox's .run.json before the workspace exists). A run recorded as running
        whose process is gone is shown as interrupted."""
        rec = autorun.read_record(self.root / name) or _read(self.inbox / name / ".run.json")
        if rec and rec.get("state") == "running" and not self.running(name) and not _alive(rec.get("pid")):
            code = self.procs[name].returncode if name in self.procs else None
            rec = dict(rec, state="interrupted", message="the run's process ended before it recorded its end"
                       + (f" (exit code {code})" if code is not None else ""))
        return rec

    def log(self, name: str) -> str:
        p = self.inbox / name / autorun.LOG_FILE
        if not p.is_file():
            return ""
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-LOG_TAIL:])

    def queued(self, name: str) -> int | None:
        """Place in the queue (1 = next), or None."""
        with self.lock:
            return next((i + 1 for i, q in enumerate(self.queue) if q["name"] == name), None)

    def estimate(self, name: str) -> dict | None:
        """Where a run of an inbox folder would start, and the estimated agent cost of the stages from there
        (nnc/costmodel.py). Cached in inbox/<name>/.estimate.json for the same inputs and start."""
        folder = self.inbox / name
        box = autorun.read_inbox(folder)
        if box["problems"]:
            return None
        inputs = autorun.input_hashes(folder)
        start, why = autorun.resume_stage(autorun.read_record(self.root / name), inputs)
        cache = folder / ".estimate.json"
        old = _read(cache)
        if old and old.get("inputs") == inputs and old.get("start") == start:
            return old
        est = None
        if start is not None:
            try:
                tokens = costmodel.document_tokens([box["spec"]] + box["standards"])
                est = costmodel.estimate(tokens, flow.STAGES[flow.STAGES.index(start):])
            except Exception:  # an unreadable document: the run's ingest says why
                est = None
        out = {"inputs": inputs, "start": start, "why": why, "estimate": est}
        try:
            cache.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        except OSError:
            pass
        return out

    def start(self, name: str, backend: str, gated: bool, max_cost: float | None = None,
              jobs: int | None = None) -> str:
        """Run `nnc run <name>` now, or queue it when every slot is taken. Returns "started" or "queued"."""
        autorun.check_name(name)
        if backend not in ("claude", "replay", "manual"):
            raise ProjectError(f"unknown backend {backend}")
        if max_cost is not None and max_cost < 0:
            raise ProjectError("the cost cap must be 0 or more")
        box = autorun.read_inbox(self.inbox / name)
        if box["problems"]:
            raise ProjectError("; ".join(box["problems"]))
        job = {"name": name, "backend": backend, "gated": gated, "max_cost": max_cost, "jobs": jobs}
        with self.lock:
            if self.running(name) or any(q["name"] == name for q in self.queue):
                raise ProjectError(f"{name} is already running or queued")
            self.queue.append(job)
            self.pump()
            return "queued" if self.queued(name) else "started"

    def pump(self) -> None:
        """Start queued runs while there are free slots (called on each request and by a timer)."""
        with self.lock:
            while self.queue and sum(self.running(n) for n in list(self.procs)) < self.parallel:
                self._launch(self.queue.pop(0))

    def _launch(self, job: dict) -> None:
        name = job["name"]
        folder = self.inbox / name
        argv = ([sys.executable, "-m", "nnc", "--root", str(self.root.resolve()), "run", name,
                 "--inbox", str(self.inbox.resolve()), "--backend", job["backend"]]
                + (["--gated"] if job["gated"] else [])
                + (["--max-cost", f"{job['max_cost']:g}"] if job["max_cost"] is not None else [])
                + (["--jobs", str(job["jobs"])] if job["jobs"] else []))
        log_p = folder / autorun.LOG_FILE
        if log_p.is_file():  # keep the log of the previous run next to its record in the history
            prev = autorun.read_record(self.root / name) or {}
            old = folder / "logs" / f"{autorun.stamp(prev.get('started') or '') or 'earlier'}.log"
            old.parent.mkdir(exist_ok=True)
            log_p.replace(old)
        log = open(log_p, "w", encoding="utf-8")
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
        self.procs[name] = subprocess.Popen(argv, cwd=self.cwd, stdout=log, stderr=subprocess.STDOUT,
                                            stdin=subprocess.DEVNULL, env=env, creationflags=flags,
                                            start_new_session=os.name != "nt")
        log.close()

    def stop(self, name: str) -> None:
        with self.lock:
            if any(q["name"] == name for q in self.queue):   # not started yet: leave the queue
                self.queue = [q for q in self.queue if q["name"] != name]
                return
        p = self.procs.get(name)
        if p is None or p.poll() is not None:
            return
        if os.name == "nt":  # the whole tree: the flow starts simulators and agents
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        else:
            import signal
            os.killpg(p.pid, signal.SIGTERM)

    def save_upload(self, fields: dict[str, list]) -> str:
        """Write the uploaded files into inbox/<name>/; returns the name."""
        name = autorun.check_name((fields.get("name") or [""])[0].strip())
        folder = self.inbox / name
        spec = [f for f in fields.get("spec") or [] if isinstance(f, tuple) and f[0]]
        stds = [f for f in fields.get("standards") or [] if isinstance(f, tuple) and f[0]]
        rtl = [f for f in fields.get("rtl") or [] if isinstance(f, tuple) and f[0]]
        if not folder.is_dir() and (not spec or not rtl):
            raise ProjectError("a new design needs a specification and at least one RTL file")
        if len(spec) > 1:
            raise ProjectError("give one specification file; the standards it refers to go in 'Standards'")
        written = []
        for kind, files, ext in (("spec", spec, autorun.SPEC_EXT), ("standards", stds, autorun.SPEC_EXT),
                                 ("rtl", rtl, autorun.RTL_EXT)):
            for fname, data in files:
                rel = _safe_rel(fname)
                if rel is None or Path(rel).suffix.lower() not in ext:
                    raise ProjectError(f"{fname}: not a {kind} file ({' '.join(ext)})")
                written.append((kind, rel, data))
        if spec and (folder / "spec").is_dir():
            shutil.rmtree(folder / "spec")
        for kind, rel, data in written:
            dst = folder / kind / (Path(rel).name if kind != "rtl" else rel)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
        top = (fields.get("top") or [""])[0].strip()
        cfg_p = folder / "inbox.json"
        cfg = _read(cfg_p) or {}
        if top:
            if not re.match(r"^[A-Za-z_]\w*$", top):
                raise ProjectError(f"invalid top module name '{top}'")
            cfg["top"] = top
            cfg_p.write_text(json.dumps(cfg, indent=1) + "\n", encoding="utf-8")
        return name


def _alive(pid) -> bool:
    """Is a process with this id running? (A run started from a terminal is not a child of the dashboard.)"""
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":  # os.kill(pid, 0) would end the process on Windows
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"], capture_output=True,
                           text=True, errors="replace")
        return f'"{pid}"' in r.stdout
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _safe_rel(fname: str) -> str | None:
    """A file name of an upload as a relative path with no way out of its folder (folder uploads keep their
    sub-folders); None when it is not one."""
    parts = [p for p in re.split(r"[\\/]+", fname) if p not in ("", ".")]
    if not parts or any(p == ".." or not re.match(r"^[\w.+-]+$", p) or p.startswith(".") for p in parts):
        return None
    return "/".join(parts[1:] if len(parts) > 1 else parts)  # a folder upload's first part is the folder


# ------------------------------------------------------------------------------------------ pages
CSS = """
:root{--bg:#f7f7f5;--panel:#fff;--ink:#1d1d1f;--mute:#5f6368;--line:#e2e2de;--accent:#2b59c3;--ok:#1e7a3c;
--warn:#a15c00;--bad:#b3261e;--chip:#eef1f7;--code:#f1f1ee}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#141416;--panel:#1d1d20;--ink:#ececec;
--mute:#a0a0a8;--line:#323238;--accent:#8fb0ff;--ok:#6fcf8f;--warn:#f0b050;--bad:#ff8a80;--chip:#262a33;
--code:#26262a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,
"Segoe UI",Roboto,sans-serif}a{color:var(--accent);text-underline-offset:3px}td{overflow-wrap:anywhere}
.card .v.s{font-size:15px;line-height:1.35}header{background:var(--panel);border-bottom:1px solid var(--line);
padding:12px 16px}header .in{max-width:1180px;margin:0 auto;display:flex;gap:16px;align-items:baseline;flex-wrap:wrap}
header b{font-size:17px}header span{color:var(--mute);font-size:13px}main{max-width:1180px;margin:0 auto;padding:16px}
section{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px;margin:0 0 16px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:0 0 12px}h3{font-size:15px}.mute{color:var(--mute)}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:6px 8px;
border-bottom:1px solid var(--line);vertical-align:top}th{font-weight:600;color:var(--mute);font-size:13px}
td.r,th.r{text-align:right}code{background:var(--code);padding:1px 4px;border-radius:4px;font-size:13px}
pre{background:var(--code);padding:10px;border-radius:6px;overflow-x:auto;font-size:12.5px;line-height:1.45}
pre code{background:none;padding:0}.chip{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12.5px;
background:var(--chip);white-space:nowrap}.ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--bad)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px}.card{border:1px solid
var(--line);border-radius:8px;padding:10px}.card .v{font-size:20px;font-weight:600}.card .k{color:var(--mute);
font-size:12.5px}form.up{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
label{display:block;font-size:13px;color:var(--mute);margin-bottom:3px}input[type=text],select{width:100%;padding:6px 8px;
border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink)}input[type=file]{width:100%;
font-size:13px}button{padding:7px 14px;border-radius:6px;border:1px solid var(--accent);background:var(--accent);
color:var(--panel);font-weight:600;cursor:pointer}button.alt{background:transparent;color:var(--accent)}
button.stop{border-color:var(--bad);background:transparent;color:var(--bad)}.row{display:flex;gap:8px;flex-wrap:wrap;
align-items:center}.md h1{font-size:20px}.md h2{font-size:17px;margin-top:20px}.md h3{font-size:15px}.md table{margin:8px 0}
.note{border-left:3px solid var(--warn);padding:6px 10px;background:var(--code);border-radius:4px;font-size:14px}
blockquote{border-left:3px solid var(--line);margin:0;padding-left:12px;color:var(--mute)}
@media (max-width:640px){main{padding:12px}section{padding:12px}}
"""


def _page(title: str, body: str, refresh: int | None = None) -> bytes:
    meta = f'<meta http-equiv="refresh" content="{refresh}">' if refresh else ""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1">{meta}<title>{_esc(title)}</title><style>{CSS}</style>'
            f'</head><body><header><div class="in"><b><a href="/" style="color:inherit;text-decoration:none">NNC '
            f'Pipeline</a></b><span>specification-driven RTL verification · nnc {__version__} · local dashboard'
            f'</span></div></header><main>{body}</main></body></html>').encode("utf-8")


def _state_chip(state: str | None) -> str:
    if not state:
        return '<span class="chip mute">not run</span>'
    cls = {"done": "ok", "running": "warn", "stopped_at_gate": "warn", "stopped_budget": "warn", "budget": "warn",
           "queued": "warn", "needs_input": "bad", "failed": "bad", "interrupted": "bad"}.get(state, "")
    return f'<span class="chip {cls}">{_esc(STATE_LABEL.get(state, state))}</span>'


def _pct(v) -> str:
    return "–" if v is None else f"{v:g} %"


def _formal_text(fm: dict | None) -> str:
    if not fm:
        return "–"
    order = ("PROVEN", "BOUNDED", "TIMEOUT", "UNSUPPORTED", "VACUOUS", "CEX", "ERROR")
    return ", ".join(f"{fm[k]} {k.lower()}" for k in order if fm.get(k)) or "–"


def _gates_text(gates: list) -> str:
    if not gates:
        return "–"
    ok = sum(1 for _g, s, _d in gates if s == "APPROVED")
    g4 = next((s for g, s, _d in gates if g == "G4_signoff"), None)
    return f"{ok}/{len(gates)} approved" + (f" · G4 {g4.lower()}" if g4 and g4 != "APPROVED" else "")


def home(db: Dashboard, msg: str = "") -> bytes:
    names = db.designs()
    inbox_only = [n for n in autorun.list_inbox(db.inbox) if n not in names]
    rows = []
    for n in names + inbox_only:
        num = numbers(db.root / n) if n in names else {}
        rec = db.record(n)
        cov = num.get("coverage") or {}
        cov_t = " · ".join(f"{k[:4]} {_pct(cov[k])}" for k in ("line", "block", "expression", "toggle") if k in cov)
        t = num.get("tests")
        c = num.get("checks")
        m = num.get("mutation")
        src = "inbox" if (db.inbox / n).is_dir() else "designs"
        rows.append(f'<tr><td><a href="/d/{n}">{_esc(n)}</a></td><td class="mute">{src}</td>'
                    f'<td class="r">{f"{t[0]}/{t[1]}" if t else "–"}</td><td class="r">{f"{c[0]}/{c[1]}" if c else "–"}</td>'
                    f'<td>{cov_t or "–"}</td><td>{_formal_text(num.get("formal"))}</td>'
                    f'<td class="r">{_pct(m[0]) if m else "–"}</td><td>{_gates_text(num.get("gates"))}</td>'
                    f'<td>{_state_chip("queued" if db.queued(n) else rec and rec.get("state"))}</td></tr>')
    claude = find_claude()      # as the agent backend finds it (NNC_CLAUDE_BIN, PATH, VS Code extension)
    body = (f'{f"<p class=note>{_esc(msg)}</p>" if msg else ""}'
            '<section><h1>Add a design</h1><p class="mute">Give the specification of the block and its RTL. The '
            'files go to <code>inbox/&lt;name&gt;/</code>; the run makes <code>designs/&lt;name&gt;/</code> and '
            'writes the results there. Without review, every result is marked UNREVIEWED: a hardware designer '
            'still has to review the gates before the report can be signed off.</p>'
            '<form class="up" method="post" action="/upload" enctype="multipart/form-data">'
            '<div><label>Name (letters, digits, _)</label><input type="text" name="name" required '
            'pattern="[A-Za-z][A-Za-z0-9_\\-]*" placeholder="my_fifo"></div>'
            '<div><label>Top module (optional, found by the intake)</label><input type="text" name="top" '
            'placeholder="m_my_fifo"></div>'
            f'<div><label>Specification: one file ({" ".join(autorun.SPEC_EXT)})</label>'
            '<input type="file" name="spec" accept="' + ",".join(autorun.SPEC_EXT) + '"></div>'
            '<div><label>Standards it refers to (optional, several)</label>'
            '<input type="file" name="standards" multiple accept="' + ",".join(autorun.SPEC_EXT) + '"></div>'
            '<div><label>RTL files (several; .sv .v .svh .vh, filelist.f)</label>'
            '<input type="file" name="rtl" multiple></div>'
            '<div><label>Agents</label><select name="backend">'
            '<option value="claude">Claude Code (agent cost)</option>'
            '<option value="replay">replay: cached answers only, no cost</option></select>'
            + ('' if claude else '<div class="mute" style="font-size:12.5px">Claude Code was not found (PATH, '
               'NNC_CLAUDE_BIN, VS Code extension): install it to run the agents</div>') + '</div>'
            '<div><label>Gates</label><select name="gated"><option value="">run to the report (UNREVIEWED)</option>'
            '<option value="1">stop at each gate for review</option></select></div>'
            '<div><label>Cost cap, USD (empty: the high end of the estimate)</label><input type="text" '
            'name="max_cost" inputmode="decimal" placeholder="estimate"></div>'
            '<div class="row" style="align-self:end"><button name="go" value="run">Upload and run</button>'
            '<button class="alt" name="go" value="save">Upload only</button></div></form></section>'
            '<section><h2>Designs</h2><div class="tw"><table><thead><tr><th>Design</th><th>From</th>'
            '<th class="r">Tests passing</th><th class="r">Checks PASS</th><th>Coverage</th><th>Formal</th>'
            '<th class="r">Mutation</th><th>Gates</th><th>Last run</th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table></div><p class="mute">Numbers come from each design\'s '
            '<code>work/</code> files. G4 (sign-off) is for a hardware designer; the flow never signs it.</p>'
            '</section>')
    return _page("NNC dashboard", body)


def _link_for(name: str, base: str):
    """Links of a rendered file: inside the workspace, to its page here; elsewhere, plain text."""
    def link(url: str):
        if re.match(r"^[a-z]+://", url) or url.startswith("mailto:"):
            return url
        if url.startswith("#"):
            return url
        target = posixpath.normpath(posixpath.join(posixpath.dirname(base), url.split("#")[0]))
        if target.startswith("..") or target.startswith("/"):
            return None
        return f"/d/{name}/f/{urllib.parse.quote(target)}"
    return link


def design_page(db: Dashboard, name: str, msg: str = "") -> bytes:
    root = db.root / name
    is_ws = (root / "nnc_state.json").is_file()
    in_box = (db.inbox / name).is_dir()
    if not is_ws and not in_box:
        raise FileNotFoundError(name)
    rec = db.record(name)
    running = db.running(name) or (rec or {}).get("state") == "running"
    parts = [f"<p class=note>{_esc(msg)}</p>" if msg else ""]
    buttons = ""
    if in_box:
        box = autorun.read_inbox(db.inbox / name)
        place = db.queued(name)
        plan = ""
        if db.running(name):
            buttons = (f'<form method="post" action="/stop/{name}"><button class="stop">Stop</button></form>')
        elif place:
            buttons = (f'<form method="post" action="/stop/{name}" class="row"><span class="chip warn">queued, '
                       f'#{place}</span><button class="stop">Leave the queue</button></form>')
        elif not box["problems"]:
            est = db.estimate(name) or {}
            e = est.get("estimate")
            if est.get("start") is None:
                plan = (f'<p class="mute">{_esc(est.get("why", ""))}: a run would do nothing. To run stages again: '
                        f'<code>nnc run {_esc(name)} --from &lt;stage&gt;</code>.</p>')
            else:
                plan = (f'<p>The next run starts at <b>{_esc(est["start"])}</b> ({_esc(est.get("why", ""))}).'
                        + (f' Estimated agent cost of these stages: <b>{e["low"]:.2f}–{e["high"]:.2f} USD</b> '
                           f'(middle {e["mid"]:.2f}), for {e["tokens"]} document tokens. The range held for '
                           f'{_esc(e["holdout"])} committed designs; a design that needs much repair can cost '
                           'more, which the cost cap stops.' if e else "") + "</p>")
                cap = f"{math.ceil(e['high'])}" if e else ""
                buttons = (f'<form method="post" action="/run/{name}" class="row"><select name="backend">'
                           '<option value="claude">Claude Code (agent cost)</option>'
                           '<option value="replay">replay (no cost)</option></select><select name="gated">'
                           '<option value="">to the report (UNREVIEWED)</option><option value="1">stop at gates'
                           '</option></select><label style="margin:0">cap USD <input type="text" name="max_cost" '
                           f'inputmode="decimal" value="{cap}" style="width:70px"></label><button>Run</button></form>')
        files = ", ".join(_esc(p.name) for p in ([box["spec"]] if box["spec"] else []) + box["standards"])
        probs = "".join(f"<li class=bad>{_esc(p)}</li>" for p in box["problems"])
        sc = spec_check(db, name) if box["spec"] and not db.running(name) else None
        if sc is not None:
            found = sc.get("findings") or []
            errs = sum(1 for f in found if f.get("severity") == "error")
            items = "".join(f'<li class="{"bad" if f.get("severity") == "error" else "warn"}">{_esc(f.get("message"))}'
                            "</li>" for f in found[:40])
            counts = (f'{sc.get("ports", "?")} ports, {sc.get("parameters", "?")} parameters, '
                      f'{sc.get("requirements", "?")} requirement IDs, {sc.get("normative", "?")} normative sentences'
                      if "ports" in sc else "")
            match = {True: "; the port names match the RTL", False: "; the port names do not match the RTL"}.get(
                sc.get("port_match"), "")
            plan += (f'<details{" open" if errs else ""}><summary>Specification check (no agent): '
                     f'{"<b class=bad>" + str(errs) + " error(s)</b>, " if errs else ""}{len(found) - errs} warning(s)'
                     f'</summary><p class="mute">{counts}{match}. What the flow reads from the specification; '
                     'docs/SPEC_TEMPLATE.md gives the shape it reads best.</p>'
                     + (f"<ul>{items}</ul>" if items else "<p>Nothing to report.</p>") + "</details>")
        parts.append(f'<section><div class="row" style="justify-content:space-between"><div><h1>{_esc(name)}</h1>'
                     f'<span class="mute">inbox/{_esc(name)}: specification {files or "–"}; {len(box["rtl"])} RTL '
                     f'file(s)</span></div>{buttons}</div>{plan}{f"<ul>{probs}</ul>" if probs else ""}</section>')
    else:
        parts.append(f'<section><h1>{_esc(name)}</h1><span class="mute">designs/{_esc(name)} (shown here, not '
                     'run from here)</span></section>')
    if rec:
        steps = "".join(f'<tr><td>{_esc(s["name"])}</td><td>{_state_chip(s.get("state"))}</td>'
                        f'<td class="r">{s.get("seconds", "")}</td><td>{_esc(s.get("note", ""))}</td></tr>'
                        for s in rec.get("steps") or [])
        fin = f', finished {_esc(rec["finished"])}' if rec.get("finished") else ""
        message = f'<p>{_esc(rec["message"])}</p>' if rec.get("message") else ""
        if rec.get("cost_usd") is not None or rec.get("max_cost_usd") is not None:
            cap = rec.get("max_cost_usd")
            message += (f'<p class="mute">agent cost of this run: {rec.get("cost_usd") or 0:.2f} USD'
                        + (f' (cap {cap:.2f} USD)' if cap is not None else " (no cap)") + "</p>")
        parts.append(f'<section><h2>Run {_state_chip(rec.get("state"))}</h2><p class="mute">started '
                     f'{_esc(str(rec.get("started")))}, mode {_esc(str(rec.get("mode")))}, agents '
                     f'{_esc(str(rec.get("backend")))}{fin}</p>{message}'
                     f'<div class="tw"><table><thead><tr><th>Step</th><th>State</th><th class="r">Seconds</th>'
                     f'<th>Note</th></tr></thead><tbody>{steps}</tbody></table></div></section>')
    hist = autorun.history(root) if is_ws else []
    if len(hist) > 1 or (hist and not rec):
        rows = []
        for h in hist:
            st = autorun.stamp(h.get("started") or "")
            has_log = (db.inbox / name / "logs" / f"{st}.log").is_file()
            rows.append(f'<tr><td>{_esc(h.get("started"))}</td><td>{_esc(h.get("mode"))}</td>'
                        f'<td>{_esc(h.get("backend"))}</td><td>{_state_chip(h.get("state"))}</td>'
                        f'<td>{_esc(h.get("start") or "–")}</td><td class="r">{(h.get("cost_usd") or 0):.2f}</td>'
                        f'<td class="r">{_duration(h)}</td><td>'
                        + (f'<a href="/d/{name}/log/{st}">log</a>' if has_log else "") + "</td></tr>")
        parts.append('<section><h2>Earlier runs</h2><div class="tw"><table><thead><tr><th>Started</th><th>Mode</th>'
                     '<th>Agents</th><th>State</th><th>From</th><th class="r">USD</th><th class="r">Minutes</th>'
                     '<th></th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div></section>")
    log = db.log(name) if in_box else ""
    if log:
        parts.append(f'<section><h2>Log (last {LOG_TAIL} lines{", refreshed every 4 s" if running else ""})</h2>'
                     f'<pre>{_esc(log)}</pre></section>')
    if is_ws:
        num = numbers(root)
        cards = []
        if num.get("tests"):
            t = num["tests"]
            cards.append(("Tests passing", f"{t[0]}/{t[1]}", "ok" if t[0] == t[1] else "warn"))
        if num.get("checks"):
            c = num["checks"]
            cards.append(("Checks PASS", f"{c[0]}/{c[1]}", "ok" if c[0] == c[1] else "warn"))
        for k, v in (num.get("coverage") or {}).items():
            cards.append((f"Coverage {k}", _pct(v), ""))
        if num.get("mutation"):
            m = num["mutation"]
            cards.append(("Mutation score", f"{_pct(m[0])} ({m[1]}/{m[2]})", ""))
        if num.get("formal"):
            cards.append(("Formal", _formal_text(num["formal"]), ""))
        if cards:
            unrev = num.get("unreviewed")
            summ = readable.summary(root)
            nfail = len(readable.failures(root))
            try:
                gaps = readable.untested_lines(readable.untested(root))
            except Exception:  # noqa: BLE001 - the page shows the rest
                gaps = []
            more = [f'<a href="/d/{name}/failures">Failures ({nfail})</a>' if nfail else "",
                    f'<a href="/d/{name}/coverage">Coverage: what no test reached</a>' if num.get("coverage") else ""]
            parts.append('<section><h2>Results</h2>' + (
                f'<p>{_esc(summ["en"])}</p><p class="mute" lang="vi">{_esc(summ["vi"])}</p>' if summ else "") + (
                f'<p class="note">UNREVIEWED: gates {", ".join(map(_esc, unrev))} were not reviewed by a person.</p>'
                if unrev else "") + '<div class="grid">' + "".join(
                f'<div class="card"><div class="k">{_esc(k)}</div><div class="v {cls}{" s" if len(v) > 14 else ""}">'
                f'{_esc(v)}</div></div>'
                for k, v, cls in cards) + "</div>"
                + (f'<p class="row" style="margin-top:12px">{" · ".join(x for x in more if x)}</p>'
                   if any(more) else "") + "</section>")
            if gaps:
                parts.append('<section><h2>Not verified</h2><p class="mute">What the results above do not cover: '
                             'parts of the RTL the specification never names, and inputs no test changed. Found '
                             'by code from the specification, the RTL and the coverage, no agent.</p><ul>' + "".join(
                                 f'<li class="warn">{_esc(en)}<br><span class="mute" lang="vi">{_esc(vi)}</span></li>'
                                 for en, vi in gaps) + "</ul></section>")
        if num.get("gates"):
            parts.append('<section><h2>Gates</h2><div class="tw"><table><thead><tr><th>Gate</th><th>State</th>'
                         '<th>Detail</th></tr></thead><tbody>' + "".join(
                             f'<tr><td><a href="/d/{name}/gate/{_esc(g)}">{_esc(g)}</a></td><td><span class="chip '
                             f'{"ok" if s == "APPROVED" else ""}">{_esc(s)}</span></td><td class="mute">{_esc(d)}</td>'
                             '</tr>' for g, s, d in num["gates"])
                         + '</tbody></table></div><p class="mute">Open a gate to read its review sheet, answer the '
                         'open questions (G1), choose the test plan (G2) and approve under your own name. G4 is the '
                         'sign-off of a hardware designer.</p></section>')
        links = [f'<a href="/d/{name}/f/work/{f}">{t}</a>' for f, t in REPORTS if (root / "work" / f).is_file()]
        if links:
            parts.append('<section><h2>Reports</h2><div class="row">' + " · ".join(links) + "</div></section>")
        rep = root / "work" / "report.md"
        if rep.is_file():
            parts.append('<section class="md">' + md_to_html(rep.read_text(encoding="utf-8", errors="replace"),
                                                             _link_for(name, "work/report.md")) + "</section>")
    return _page(f"{name} · NNC", "".join(parts), refresh=4 if running else None)


def _duration(rec: dict) -> str:
    try:
        from datetime import datetime
        a, b = (datetime.strptime(rec[k], "%Y-%m-%dT%H:%M:%SZ") for k in ("started", "finished"))
        return f"{(b - a).total_seconds() / 60:.1f}"
    except (KeyError, TypeError, ValueError):
        return "–"


def log_page(db: Dashboard, name: str, st: str) -> bytes:
    if not re.match(r"^[0-9TZ]+$", st):
        raise FileNotFoundError(st)
    p = db.inbox / name / "logs" / f"{st}.log"
    if not p.is_file():
        raise FileNotFoundError(st)
    return _page(f"log {st} · {name}", f'<p><a href="/d/{name}">← {_esc(name)}</a> · run {_esc(st)}</p>'
                 f'<section><pre>{_esc(p.read_text(encoding="utf-8", errors="replace"))}</pre></section>')


def file_page(db: Dashboard, name: str, rel: str, hl: int | None = None) -> bytes:
    base = (db.root / name).resolve()
    target = (base / rel).resolve()
    if not target.is_relative_to(base) or not target.is_file() or target.suffix.lower() not in TEXT_EXT:
        raise FileNotFoundError(rel)
    text = target.read_text(encoding="utf-8", errors="replace")
    relp = target.relative_to(base).as_posix()
    if len(text) > 3_000_000:
        text = text[:3_000_000] + "\n... (cut)"
    if target.suffix.lower() == ".md":
        inner = '<section class="md">' + md_to_html(text, _link_for(name, relp)) + "</section>"
    elif target.suffix.lower() in (".sv", ".v", ".svh", ".vh", ".py", ".sby", ".f"):
        # source with line numbers; ?hl=N marks a line (links of the coverage and failure pages)
        rows = "".join(f'<tr id="L{i}"{" class=hl" if i == hl else ""}><td class="ln">{i}</td><td>{_esc(t)}</td></tr>'
                       for i, t in enumerate(text.split("\n"), 1))
        inner = (f'<style>table.src{{font:12.5px/1.45 ui-monospace,Consolas,monospace;width:auto}}table.src td'
                 f'{{border:0;padding:0 8px;white-space:pre;overflow-wrap:normal}}td.ln{{color:var(--mute);'
                 f'text-align:right;user-select:none}}tr.hl td{{background:var(--chip);font-weight:600}}</style>'
                 f'<section class="tw"><table class="src">{rows}</table></section>')
    else:
        inner = f"<section><pre>{_esc(text)}</pre></section>"
    return _page(f"{relp} · {name}", f'<p><a href="/d/{name}">← {_esc(name)}</a> · <code>{_esc(relp)}</code></p>'
                 + inner)


# ------------------------------------------------------------------------------------------ gates (ROADMAP 27)
SHEETS = {"G1_rules": ("rules.md", "spec_lint.md"), "G2_contract": ("contract.md",), "D1_config": ("final_config.md",),
          "D2_rtl": ("rtl_gen.md",), "G3_verif_sources": ("review_packet.md",), "G4_signoff": ("report.md",
                                                                                            "review_packet.md")}
WEB_NOTE = "[approved in the nnc dashboard by the name entered]"
G4_CONFIRM = ("I am a hardware designer, I reviewed the report, the failures and the review packet of this design, "
              "and I sign off its verification under my own name.")


def _busy(db: Dashboard, name: str) -> None:
    """Gate decisions change the files a run reads: refuse them while a run of the design goes on."""
    if db.running(name) or db.queued(name) or ((db.record(name) or {}).get("state") == "running"):
        raise ProjectError(f"{name} is running or queued: decide after the run ends (or stop it)")


def _design(db: Dashboard, name: str) -> Design:
    autorun.check_name(name)
    return Design.open(db.root / name)


def answer_question(db: Dashboard, name: str, number: str, text: str, by: str) -> str:
    """G1: the decision on an open question, written as `nnc answer` writes it."""
    from nnc import review
    _busy(db, name)
    d = _design(db, name)
    path = d.work / "rules.json"
    if not path.is_file():
        raise ProjectError("no work/rules.json yet: the run has not reached the review")
    try:
        res = review.record_answer(json.loads(path.read_text(encoding="utf-8")), int(number), text or "", by or "")
    except ValueError as e:
        raise ProjectError(str(e)) from None
    review.write_outputs(res, d.work)
    left = sum(1 for q in res["questions"] if not q.get("decision"))
    return f"decision recorded for question {number}; {left} open question(s) left"


def select_checks(db: Dashboard, name: str, chosen: list[str], by: str, reason: str) -> str:
    """G2: the test plan, written as `nnc plan --select` writes it (every check selected = all)."""
    from nnc import contract as contract_mod
    _busy(db, name)
    d = _design(db, name)
    path = d.work / "contract.json"
    if not path.is_file():
        raise ProjectError("no work/contract.json yet")
    if not (by or "").strip():
        raise ProjectError("a test-plan selection needs the name of the person who decides")
    c = json.loads(path.read_text(encoding="utf-8"))
    ids = [x["id"] for x in c["checks"]]
    keep = [i for i in ids if i in set(chosen)]
    if not keep:
        raise ProjectError("select at least one check")
    if len(keep) < len(ids) and not (reason or "").strip():
        raise ProjectError("leaving checks out needs a reason")
    contract_mod.select_checks(c, None if len(keep) == len(ids) else keep, by.strip(), (reason or "").strip())
    contract_mod.write_outputs(c, d.work)
    return (f"test plan: {len(keep)} of {len(ids)} checks selected by {by.strip()}; the contract changed, so G2 "
            "must be approved again")


def approve_gate(db: Dashboard, name: str, gate: str, by: str, note: str, confirm: str = "") -> str:
    """An approval made on the page: the reviewer's name and a note are required; G4 also needs the
    confirmation that the person signing is a hardware designer. The note records that it was made here."""
    _busy(db, name)
    d = _design(db, name)
    if gate not in d.gates():
        raise ProjectError(f"unknown gate {gate}")
    if not (by or "").strip():
        raise ProjectError("an approval needs the reviewer's name")
    if not (note or "").strip():
        raise ProjectError("an approval needs a review note (what was read, what was decided)")
    if gate == "G4_signoff" and confirm != "yes":
        raise ProjectError("G4 is a sign-off by a hardware designer: tick the confirmation to sign")
    st = d.approve(gate, by, f"{note.strip()} {WEB_NOTE}")
    return f"{gate}: {st.state} ({st.detail})"


def revoke_gate(db: Dashboard, name: str, gate: str) -> str:
    _busy(db, name)
    d = _design(db, name)
    if gate not in d.gates():
        raise ProjectError(f"unknown gate {gate}")
    d.revoke(gate)
    return f"{gate}: approval revoked"


def gate_page(db: Dashboard, name: str, gate: str, msg: str = "") -> bytes:
    root = db.root / name
    if not (root / "nnc_state.json").is_file():
        raise FileNotFoundError(name)
    d = Design.open(root)
    if gate not in d.gates():
        raise FileNotFoundError(gate)
    st = next(s for s in d.status() if s.gate == gate)
    rec = (d._read_state().get("gates") or {}).get(gate) or {}
    busy = db.running(name) or bool(db.queued(name))
    parts = [f"<p class=note>{_esc(msg)}</p>" if msg else "",
             f'<p><a href="/d/{name}">← {_esc(name)}</a></p><section><h1>{_esc(gate)} <span class="chip '
             f'{"ok" if st.state == "APPROVED" else "warn" if st.state in ("STALE", "PENDING") else ""}">'
             f'{_esc(st.state)}</span></h1><p class="mute">{_esc(st.detail)}</p>'
             + (f'<p>Note of the approval: {_esc(rec.get("note", ""))}</p>' if rec.get("note") else "")]
    sheets = [f'<a href="/d/{name}/f/work/{f}">{_esc(f)}</a>' for f in SHEETS.get(gate, ())
              if (root / "work" / f).is_file()]
    parts.append("<p>Read before deciding: " + (" · ".join(sheets) or "no review sheet yet") + "</p>"
                 + ('<p class="note">A run of this design is going on or queued: decisions wait until it ends.</p>'
                    if busy else "") + "</section>")
    if gate == "G1_rules":
        rules = _read(root / "work" / "rules.json") or {}
        rows = []
        for i, q in enumerate(rules.get("questions") or [], 1):
            dec = q.get("decision")
            body = (f'<p class="ok">Decided by {_esc(dec.get("by"))} ({_esc(dec.get("at"))}): {_esc(dec.get("answer"))}'
                    '</p>' if dec else "")
            rows.append(f'<div class="card" style="margin:0 0 10px"><b>Question {i}</b> <span class="mute">rules '
                        f'{_esc(", ".join(q.get("rules") or []))}</span><p>{_esc(q.get("question", ""))}</p>'
                        f'<p class="mute">{_esc(q.get("note", ""))}</p>{body}'
                        f'<form method="post" action="/d/{name}/answer" class="up"><input type="hidden" '
                        f'name="number" value="{i}"><div><label>{"New decision" if dec else "Decision"}</label>'
                        '<input type="text" name="text" required></div><div><label>Your name</label><input '
                        'type="text" name="by" required></div><div class="row" style="align-self:end">'
                        '<button>Record the decision</button></div></form></div>')
        parts.append("<section><h2>Open questions</h2>" + ("".join(rows) or "<p>No open question.</p>")
                     + '<p class="mute">A decision is written to <code>work/rules.json</code> like '
                       '<code>nnc answer</code>; it changes the G1 artifact, so G1 has to be approved after it.</p>'
                     "</section>")
    if gate == "G2_contract":
        c = _read(root / "work" / "contract.json") or {}
        sel = c.get("selection") or {}
        on = set(sel.get("checks") or []) if sel.get("mode") == "selected" else None
        rows = "".join(f'<tr><td><input type="checkbox" name="check" value="{_esc(x["id"])}"'
                       f'{" checked" if on is None or x["id"] in on else ""}></td><td>{_esc(x["id"])}</td>'
                       f'<td>{_esc(x.get("kind", ""))}</td><td>{_esc(x.get("title", ""))}</td></tr>'
                       for x in c.get("checks") or [])
        if rows:
            now = (f'{len(sel.get("checks") or [])} selected by {_esc(sel.get("by"))}' if sel.get("mode") == "selected"
                   else f'all, by {_esc(sel.get("by"))}' if sel else "all (default, not recorded)")
            parts.append(f'<section><h2>Test plan</h2><p class="mute">Now: {now}. A check left out is reported '
                         'NOT_SELECTED, never PASS.</p><form method="post" action="/d/' + name + '/plan">'
                         '<div class="tw"><table><thead><tr><th></th><th>Check</th><th>Kind</th><th>Title</th></tr>'
                         f'</thead><tbody>{rows}</tbody></table></div><div class="up" style="margin-top:10px">'
                         '<div><label>Your name</label><input type="text" name="by" required></div><div><label>'
                         'Reason (needed when checks are left out)</label><input type="text" name="reason"></div>'
                         '<div class="row" style="align-self:end"><button>Record the test plan</button></div></div>'
                         "</form></section>")
    if st.state == "BLOCKED":
        parts.append(f'<section><h2>Approve</h2><p>{_esc(st.detail)}: approve those first.</p></section>')
    else:
        g4 = gate == "G4_signoff"
        warn = ('<p class="note"><b>G4 is the sign-off of a hardware designer.</b> It says the design is verified '
                'against its specification. Only a person qualified to judge the RTL signs it; an assistant never '
                'signs it, and a student or a tool user should not either.</p>' if g4 else "")
        stale = (f'<p class="note">The gate is STALE: {_esc(st.detail)}. Read what changed before approving again.'
                 '</p>' if st.state == "STALE" else "")
        confirm = (f'<div style="grid-column:1/-1"><label style="color:var(--ink)"><input type="checkbox" '
                   f'name="confirm" value="yes"> {_esc(G4_CONFIRM)}</label></div>' if g4 else "")
        approve = ("" if st.state == "APPROVED" else
                   f'<form method="post" action="/d/{name}/approve/{gate}" class="up">'
                   '<div><label>Your name (recorded as the reviewer)</label><input type="text" name="by" required>'
                   '</div><div><label>Review note (what you read, what you decided)</label><input type="text" '
                   f'name="note" required></div>{confirm}<div class="row" style="align-self:end"><button>'
                   f'{"Sign off" if g4 else "Approve"}</button></div></form>')
        revoke = (f'<form method="post" action="/d/{name}/revoke/{gate}" style="margin-top:10px"><button '
                  'class="stop">Revoke the approval</button></form>' if rec else "")
        parts.append(f'<section><h2>{"Sign off" if g4 else "Approve"}</h2>{warn}{stale}{approve}{revoke}'
                     '<p class="mute">An approval made here is recorded under the name entered, with a note that '
                     'it was made in the dashboard. It is the same record as <code>nnc gate approve</code>. After '
                     'it, <b>Run</b> on the design page goes on from this gate.</p></section>')
    return _page(f"{gate} · {name}", "".join(parts))


# ------------------------------------------------------------------------------------------ results (ROADMAP 28)
def _rtl_link(name: str, rel: str | None, line, label: str | None = None) -> str:
    text = _esc(label or f"{Path(rel).name if rel else ''}:{line}")
    if not rel:
        return text
    return f'<a href="/d/{name}/f/{urllib.parse.quote(rel)}?hl={int(line or 0)}#L{int(line or 0)}">{text}</a>'


def failures_page(db: Dashboard, name: str) -> bytes:
    root = db.root / name
    if not (root / "nnc_state.json").is_file():
        raise FileNotFoundError(name)
    items = readable.failures(root)
    cards = []
    for f in items:
        cause = f["cause_text"]
        chip = (f'<span class="chip {"bad" if f["cause"] == "A_rtl_wrong" else "warn"}">{_esc(cause[0])} · '
                f'{_esc(cause[1])}</span>' if cause else '<span class="chip">not analysed by the triage</span>')
        tests = "".join(f'<li><code>{_esc(t["name"])}</code>: {_esc(t["message"][:400])}</li>' for t in f["tests"])
        rules = "".join(f'<li><b>{_esc(r["rule"])}</b> ({_esc(r.get("doc") or "")} §{_esc(r.get("section") or "")}): '
                        f'{_esc(r["statement"])}' + "".join(f'<blockquote>{_esc(q)}</blockquote>' for q in r["quotes"])
                        + "</li>" for r in f["rules"][:6])
        a = f["analysis"] or {}
        analysis = "".join(f'<p><b>{k}</b> {_esc(a[key])}</p>' for key, k in (
            ("spec_says", "The specification says:"), ("rtl_does", "The RTL does:"), ("test_does", "The test does:"),
            ("options", "What to do:")) if a.get(key))
        waves = " ".join(f'<a href="/d/{name}/wave/{_esc(Path(t).stem)}">waveform {_esc(Path(t).stem)}</a>'
                         for t in f["traces"])
        fails = f" ({f['fails']} assertion failures)" if str(f.get("fails") or "0") not in ("0", "") else ""
        status = " · ".join(x for x in (f"simulation {f['status']}{fails}" if f["status"] else "",
                                        f"formal {f['formal']}" if f["formal"] else "") if x)
        cards.append(f'<section><h2>{_esc(f["check"])} {_esc(f["title"])}</h2><p class="row">{chip}'
                     f'<span class="mute">{_esc(status)}</span>{waves}</p>'
                     + (f"<h3>Failing tests</h3><ul>{tests}</ul>" if tests else "")
                     + (f"<h3>Rules it checks</h3><ul>{rules}</ul>" if rules else "")
                     + (f'<details><summary>Analysis of the triage</summary>{analysis}</details>' if analysis else "")
                     + "</section>")
    head = (f'<p><a href="/d/{name}">← {_esc(name)}</a></p><section><h1>Failures of {_esc(name)}</h1><p>'
            f'{len(items)} check(s) failed in simulation or have a formal counterexample. The kind of error comes from '
            'the triage agent (A9); it is an analysis to check, not a verdict. A check without an analysis was '
            'not among the groups the triage looked at.</p></section>')
    return _page(f"failures · {name}", head + ("".join(cards) or "<section><p>No failure.</p></section>"))


def coverage_page(db: Dashboard, name: str) -> bytes:
    root = db.root / name
    if not (root / "nnc_state.json").is_file():
        raise FileNotFoundError(name)
    g = readable.coverage_gaps(root)
    m = g["metrics"]
    cards = "".join(f'<div class="card"><div class="k">{_esc(k)}</div><div class="v">{_pct(v.get("percent"))}</div>'
                    f'<div class="k">{v.get("hit")}/{v.get("total")}</div></div>' for k, v in m.items())
    by: dict[str, list] = {}
    for u in g["uncovered"]:
        by.setdefault(u["metric"], []).append(u)
    secs = []
    for metric, rows in by.items():
        trs = "".join(f'<tr><td style="white-space:nowrap">'
                      f'{_rtl_link(name, u["rtl"], u["line"], u["file"] + ":" + str(u["line"]))}</td>'
                      f'<td>{_esc(u["what"])}</td><td class="r">{u["points"]}</td><td class="mute">'
                      f'{_esc(", ".join(x for x in u.get("detail") or [] if x != u["what"])[:160])}</td></tr>'
                      for u in rows)
        secs.append(f'<section><h2>Not reached: {_esc(metric)} ({len(rows)} places)</h2><div class="tw"><table>'
                    '<thead><tr><th>Where</th><th>What</th><th class="r">Points</th><th>Detail</th></tr></thead>'
                    f'<tbody>{trs}</tbody></table></div></section>')
    unr = g["unr"]
    proven = []
    for kind, rows in g["proven"].items():
        trs = "".join(f'<tr><td style="white-space:nowrap">'
                      f'{_rtl_link(name, u["rtl"], u["line"], u["file"] + ":" + str(u["line"]))}</td>'
                      f'<td><span class="chip ok">UNR</span></td><td>{_esc(u["what"])}</td></tr>' for u in rows[:300])
        proven.append(f'<h3>{_esc(kind)} ({len(rows)})</h3><div class="tw"><table><thead><tr><th>Where</th><th></th>'
                      f'<th>Point</th></tr></thead><tbody>{trs}</tbody></table></div>')
    if g["proven_toggle"]:
        proven.append(f'<h3>toggle bits that cannot change after reset ({len(g["proven_toggle"])} signals)</h3><p '
                      'class="mute">' + _esc(", ".join(f"{k} [{v}]" for k, v in list(g["proven_toggle"].items())[:80]))
                      + "</p>")
    head = (f'<p><a href="/d/{name}">← {_esc(name)}</a></p><section><h1>Coverage of {_esc(name)}</h1>'
            f'<div class="grid">{cards}</div><p class="mute">A place listed under "not reached" was never executed '
            'by a test. A point marked UNR was proven unreachable by SymbiYosys and is left out of the numbers. '
            'Click a place to read the RTL around it.</p></section>')
    tail = (f'<section><h2>Proven unreachable (UNR)</h2><p class="mute">{_esc(unr.get("status") or "")}</p>'
            + "".join(proven) + "</section>") if proven else ""
    return _page(f"coverage · {name}", head + ("".join(secs) or "<section><p>Every point was reached.</p></section>")
                 + tail)


WAVE_CSS = (".wave .grid{stroke:var(--line)}.wave .sig{stroke:var(--ok);stroke-width:1.5}.wave .bad{stroke:var(--bad)}"
            ".wave .bus{fill:none;stroke:var(--accent)}.wave .hit{fill:var(--bad);opacity:.15}.wave .ink{fill:var(--ink)}"
            ".wave .mute{fill:var(--mute)}")


def wave_page(db: Dashboard, name: str, trace: str) -> bytes:
    if not re.match(r"^CHK-\d+(_[A-Za-z0-9_-]+)?$", trace):
        raise FileNotFoundError(trace)
    root = db.root / name
    p = root / "work" / "formal" / f"{trace}.vcd"
    if not p.is_file():
        raise FileNotFoundError(trace)
    check = trace.split("_")[0]
    info = ((_read(root / "work" / "formal.json") or {}).get("checks") or {}).get(check) or {}
    title = next((c.get("title", "") for c in (_read(root / "work" / "contract.json") or {}).get("checks") or []
                  if c["id"] == check), "")
    vcd = readable.parse_vcd(p.read_text(encoding="utf-8", errors="replace"))
    svg = readable.vcd_svg(vcd, info.get("cex_step"))
    return _page(f"{trace} · {name}", f'<style>{WAVE_CSS}</style><p><a href="/d/{name}/failures">← failures of '
                 f'{_esc(name)}</a></p><section><h1>{_esc(check)} {_esc(title)}</h1><p>Counterexample found by '
                 f'the formal tool ({_esc(trace)}): the inputs below make the check fail'
                 + (f' at step {info["cex_step"]} (shaded)' if info.get("cex_step") is not None else "")
                 + '. One column per clock step; buses show their value in hex above 4 bits.</p><div class="tw">'
                 f'{svg}</div><p class="mute"><a href="/d/{name}/f/work/formal/{_esc(trace)}.vcd">VCD file</a></p>'
                 "</section>")


def spec_check(db: Dashboard, name: str) -> dict | None:
    """28.1: the shape of the inbox's specification, and its ports against the RTL's (from the intake of an
    earlier run). Cached in inbox/<name>/.spec_check.json for the same specification and RTL ports."""
    import hashlib
    box = autorun.read_inbox(db.inbox / name)
    if not box["spec"]:
        return None
    intake = _read(db.root / name / "work" / "intake.json") or {}
    ports = [p["name"] for p in intake.get("ports") or []]
    params = [{k: p.get(k) for k in ("name", "value", "enum")} for p in intake.get("parameters") or []]
    skip = sorted(readable.clock_reset(intake))
    top = (box["config"] or {}).get("top") or (intake.get("collect") or {}).get("top")
    key = hashlib.sha256(box["spec"].read_bytes() + json.dumps([ports, top, params, skip, 31]).encode()).hexdigest()
    cache = db.inbox / name / ".spec_check.json"
    old = _read(cache)
    if old and old.get("key") == key:
        return old["result"]
    try:
        res = readable.spec_check(box["spec"], top, ports, params, set(skip))
    except Exception as e:  # noqa: BLE001 - the page says why instead of failing
        res = {"findings": [{"severity": "error", "message": f"the check failed: {e}"}]}
    try:
        cache.write_text(json.dumps({"key": key, "result": res}, indent=1) + "\n", encoding="utf-8")
    except OSError:
        pass
    return res


# ------------------------------------------------------------------------------------------ HTTP
def parse_multipart(ctype: str, body: bytes) -> dict[str, list]:
    """Form fields of a multipart/form-data body: {name: [text or (filename, bytes)]}."""
    msg = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(
        b"Content-Type: " + ctype.encode("latin-1") + b"\r\nMIME-Version: 1.0\r\n\r\n" + body)
    out: dict[str, list] = {}
    if not msg.is_multipart():
        return out
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        fname = part.get_filename()
        data = part.get_payload(decode=True) or b""
        out.setdefault(name, []).append((fname, data) if fname is not None else data.decode("utf-8", "replace"))
    return out


COOKIE = "nnc_token"


class Handler(BaseHTTPRequestHandler):
    db: Dashboard = None  # set by make_server
    token: str | None = None  # set by make_server when the server listens beyond 127.0.0.1
    server_version = "nnc-ui"

    def log_message(self, fmt, *args):  # quiet
        pass

    def _cookie_token(self) -> str:
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE:
                return v
        return ""

    def _local(self) -> bool:
        if self.token:   # remote mode: any host name, but the token (cookie, or ?token= on a page request)
            given = self._cookie_token()
            if not given and self.command == "GET":
                given = (urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("token") or [""])[0]
            return hmac.compare_digest(given.encode(), self.token.encode())
        port = self.server.server_address[1]
        ok = {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}
        if self.headers.get("Host") not in ok:
            return False
        origin = self.headers.get("Origin")   # a form posted by a page of another site carries its origin
        return origin is None or urllib.parse.urlsplit(origin).netloc in ok

    def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8", headers: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _redirect(self, to: str):
        self._send(303, b"", headers={"Location": to})

    def _error(self, code: int, text: str):
        self._send(code, _page("Error", f'<section><h1>{code}</h1><p>{_esc(text)}</p><p><a href="/">Back</a></p>'
                                        '</section>'))

    def do_GET(self):
        if not self._local():
            return self._error(403, "only local requests addressed to this server are answered" if not self.token
                               else "give the access token printed when the dashboard started (?token=...)")
        url = urllib.parse.urlsplit(self.path)
        q = urllib.parse.parse_qs(url.query)
        if self.token and "token" in q:
            rest = urllib.parse.urlencode([(k, v) for k, vs in q.items() if k != "token" for v in vs])
            return self._send(303, b"", headers={
                "Location": url.path + (f"?{rest}" if rest else ""),
                "Set-Cookie": f"{COOKIE}={self.token}; Path=/; HttpOnly; SameSite=Strict"})
        path = urllib.parse.unquote(url.path)
        msg = (q.get("msg") or [""])[0]
        try:
            if path == "/":
                return self._send(200, home(self.db, msg))
            m = re.match(r"^/d/([A-Za-z][A-Za-z0-9_-]*)/?$", path)
            if m:
                return self._send(200, design_page(self.db, m.group(1), msg))
            m = re.match(r"^/d/([A-Za-z][A-Za-z0-9_-]*)/f/(.+)$", path)
            if m:
                hl = (q.get("hl") or [""])[0]
                return self._send(200, file_page(self.db, m.group(1), m.group(2), int(hl) if hl.isdigit() else None))
            m = re.match(r"^/d/([A-Za-z][A-Za-z0-9_-]*)/gate/([A-Za-z0-9_]+)$", path)
            if m:
                return self._send(200, gate_page(self.db, m.group(1), m.group(2), msg))
            m = re.match(r"^/d/([A-Za-z][A-Za-z0-9_-]*)/(failures|coverage)$", path)
            if m:
                fn = failures_page if m.group(2) == "failures" else coverage_page
                return self._send(200, fn(self.db, m.group(1)))
            m = re.match(r"^/d/([A-Za-z][A-Za-z0-9_-]*)/wave/([A-Za-z0-9_-]+)$", path)
            if m:
                return self._send(200, wave_page(self.db, m.group(1), m.group(2)))
            m = re.match(r"^/d/([A-Za-z][A-Za-z0-9_-]*)/log/([0-9TZ]+)$", path)
            if m:
                return self._send(200, log_page(self.db, m.group(1), m.group(2)))
            if path == "/api/designs":
                data = {n: {"numbers": numbers(self.db.root / n), "run": self.db.record(n)} for n in self.db.designs()}
                return self._send(200, json.dumps(data, default=str).encode(), "application/json")
        except FileNotFoundError:
            pass
        except Exception as e:  # a page that cannot be made says why instead of dropping the connection
            return self._error(500, f"{type(e).__name__}: {e}")
        self._error(404, "not found")

    def do_POST(self):
        if not self._local():
            return self._error(403, "only local requests addressed to this server are answered" if not self.token
                               else "the access token is missing: open the link printed when the dashboard started")
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_UPLOAD:
            return self._error(413, f"upload larger than {MAX_UPLOAD // 2**20} MB")
        body = self.rfile.read(n)
        ctype = self.headers.get("Content-Type", "")
        fields = parse_multipart(ctype, body) if ctype.startswith("multipart/form-data") else \
            {k: v for k, v in urllib.parse.parse_qs(body.decode("utf-8", "replace")).items()}
        def first(k: str) -> str:
            return next((v for v in fields.get(k) or [] if isinstance(v, str)), "")
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        def go(name: str) -> str:
            how = self.db.start(name, first("backend") or "claude", bool(first("gated")),
                                _cap(self.db, name, first("max_cost")))
            return self._redirect(f"/d/{name}?msg=" + urllib.parse.quote(how))
        try:
            if path == "/upload":
                name = self.db.save_upload(fields)
                if first("go") == "run":
                    return go(name)
                return self._redirect(f"/d/{name}?msg=" + urllib.parse.quote("files saved in inbox/" + name))
            m = re.match(r"^/(run|stop)/([A-Za-z][A-Za-z0-9_-]*)$", path)
            if m and m.group(1) == "run":
                return go(m.group(2))
            if m:
                self.db.stop(m.group(2))
                return self._redirect(f"/d/{m.group(2)}?msg=" + urllib.parse.quote("stopped"))
            m = re.match(r"^/d/([A-Za-z][A-Za-z0-9_-]*)/(answer|plan|approve|revoke)(?:/([A-Za-z0-9_]+))?$", path)
            if m:
                name, act, gate = m.group(1), m.group(2), m.group(3)
                back = f"/d/{name}/gate/" + {"answer": "G1_rules", "plan": "G2_contract"}.get(act, gate or "")
                try:
                    if act == "answer":
                        done = answer_question(self.db, name, first("number"), first("text"), first("by"))
                    elif act == "plan":
                        chosen = [v for v in fields.get("check") or [] if isinstance(v, str)]
                        done = select_checks(self.db, name, chosen, first("by"), first("reason"))
                    elif act == "approve" and gate:
                        done = approve_gate(self.db, name, gate, first("by"), first("note"), first("confirm"))
                    elif act == "revoke" and gate:
                        done = revoke_gate(self.db, name, gate)
                    else:
                        return self._error(404, "not found")
                except ProjectError as e:
                    return self._redirect(back + "?msg=" + urllib.parse.quote(f"error: {e}"))
                return self._redirect(back + "?msg=" + urllib.parse.quote(done))
        except ProjectError as e:
            back = "/" if path == "/upload" else f"/d/{path.rsplit('/', 1)[-1]}"
            return self._redirect(back + "?msg=" + urllib.parse.quote(f"error: {e}"))
        self._error(404, "not found")


def _cap(db: Dashboard, name: str, text: str) -> float | None:
    """The cost cap of a run started from a page: the number given, else the high end of the estimate
    (rounded up); None only when there is no estimate."""
    text = (text or "").strip().replace(",", ".")
    if text:
        try:
            v = float(text)
        except ValueError:
            raise ProjectError(f"cost cap '{text}' is not a number") from None
        if v < 0 or v != v:
            raise ProjectError("the cost cap must be 0 or more")
        return v
    e = (db.estimate(name) or {}).get("estimate")
    return float(math.ceil(e["high"])) if e else None


LOOPBACK = ("127.0.0.1", "localhost", "::1")


def make_server(db: Dashboard, host: str = "127.0.0.1", port: int = 8765,
                token: str | None = None) -> ThreadingHTTPServer:
    """`token`: required when `host` is not a loopback address (then every request must carry it)."""
    if host not in LOOPBACK and not token:
        raise ProjectError("a dashboard reachable from other machines needs an access token")
    handler = type("BoundHandler", (Handler,), {"db": db, "token": token if host not in LOOPBACK else None})
    srv = ThreadingHTTPServer((host, port), handler)
    srv.daemon_threads = True
    return srv


def public_url(port: int, token: str | None) -> str:
    """The address to open: in GitHub Codespaces the forwarded one, else 127.0.0.1."""
    q = f"?token={token}" if token else ""
    name, domain = os.environ.get("CODESPACE_NAME"), os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN")
    if name and domain:
        return f"https://{name}-{port}.{domain}/{q}"
    return f"http://127.0.0.1:{port}/{q}"


def serve(root: Path, inbox: Path, port: int = 8765, open_browser: bool = True, parallel: int = 1,
          host: str = "127.0.0.1", token: str | None = None) -> None:
    db = Dashboard(root, inbox, parallel=parallel)
    if host not in LOOPBACK:
        token = token or os.environ.get("NNC_UI_TOKEN") or secrets.token_urlsafe(18)

    def pump_forever():  # a queued run starts when a slot frees, even if nobody looks at a page
        while True:
            time.sleep(2)
            try:
                db.pump()
            except Exception as e:  # keep the timer alive; the page shows the run's state
                print(f"[ui] queue: {e}", file=sys.stderr)
    threading.Thread(target=pump_forever, daemon=True).start()
    srv = make_server(db, host, port, token if host not in LOOPBACK else None)
    url = public_url(srv.server_address[1], token if host not in LOOPBACK else None)
    print(f"NNC dashboard: {url}  (designs {Path(root).resolve()}, inbox {Path(inbox).resolve()}); Ctrl+C stops it",
          flush=True)
    if host not in LOOPBACK:
        print(f"listening on {host}: every request needs the access token of the link above (open it once; the "
              "browser keeps it in a cookie)", flush=True)
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
