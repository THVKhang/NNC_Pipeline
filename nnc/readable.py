"""Results in a form a reader who is not a verification engineer can follow (ROADMAP 28). Data only, no HTML:
the dashboard (nnc/ui.py) renders it.

* `spec_check`: what the flow can read from a specification before any agent runs (28.1);
* `failures`: one entry per failing check: the tests that failed, the triage's verdict, the rules it checks
  and the sentences of the specification they come from (28.2);
* `coverage_gaps`: the points no test reached, and the points proven unreachable (28.3);
* `summary`: the numbers of report.json in a few sentences, English and Vietnamese, written by code (28.4);
* `parse_vcd` / `vcd_svg`: the counterexample trace of a formal check drawn as SVG (28.5).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CAUSE = {"A_rtl_wrong": ("RTL error", "lỗi RTL"), "B_test_wrong": ("test bench error", "lỗi testbench"),
         "C_spec_unclear": ("specification unclear", "spec mơ hồ"), "undetermined": ("undetermined", "chưa rõ")}
_CHK = re.compile(r"\bCHK-\d+\b")


def _read(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
    except ValueError:
        return None


# ------------------------------------------------------------------------------------------- 28.1
def spec_check(spec: Path, top: str | None = None, rtl_ports: list[str] | None = None,
               rtl_params: list[dict] | None = None, skip: set[str] = frozenset()) -> dict:
    """The shape check of `nnc spec-check`, plus the port names of the specification against those of the RTL
    when they are known (the intake of an earlier run), and what of the RTL the specification never names
    (31.1: `skip` are the clock and reset inputs)."""
    from nnc import specdraft
    res = specdraft.check_spec(spec, top)
    if rtl_ports:
        try:
            from nnc.contract import extract_interface
            from nnc.ingest import build_index
            spec_ports = {p["name"] for p in extract_interface(build_index(spec), top=top)["ports"]
                          if not p.get("virtual")}
        except Exception:  # noqa: BLE001 - the shape check already says why the table cannot be read
            spec_ports = set()
        if spec_ports:
            rtl = set(rtl_ports)
            only_spec, only_rtl = sorted(spec_ports - rtl), sorted(rtl - spec_ports)
            if only_spec:
                res["findings"].append({"severity": "error", "message": "ports in the specification's table but "
                                        f"not in the RTL top: {', '.join(only_spec[:12])}"})
            if only_rtl:
                res["findings"].append({"severity": "error", "message": "ports of the RTL top missing from the "
                                        f"specification's table: {', '.join(only_rtl[:12])}"})
            res["port_match"] = not only_spec and not only_rtl
    if rtl_ports:
        gaps = spec_gaps([spec], [{"name": n} for n in rtl_ports], rtl_params or [], set(skip), top)
        res["gaps"] = gaps
        for en, _vi in untested_lines({"spec": gaps}):
            res["findings"].append({"severity": "warning", "message": en})
    return res


# ------------------------------------------------------------------------------------------- 28.2
def _sentences(work: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for f in sorted((work / "spec").glob("*.index.json")):
        idx = _read(f) or {}
        for sec in idx.get("sections") or []:
            for s in sec.get("sentences") or []:
                out.setdefault(f"{idx.get('doc') or f.name}|{s['id']}", s.get("text", ""))
                out.setdefault(s["id"], s.get("text", ""))
    return out


def failures(root: Path) -> list[dict]:
    """Every check that did not pass in simulation or formal, with what is known about it."""
    w = root / "work"
    rep, res, con = _read(w / "report.json") or {}, _read(w / "results.json") or {}, _read(w / "contract.json") or {}
    tri, rtm, fm = _read(w / "triage.json") or {}, _read(w / "rtm.json") or [], _read(w / "formal.json") or {}
    detail = (rep.get("checks") or {}).get("detail") or {}
    titles = {c["id"]: c for c in con.get("checks") or []}
    sent = _sentences(w)
    tests_by: dict[str, list[dict]] = {}
    loose: list[dict] = []                 # failing tests that name no check (a random regression, a crash)
    for t in res.get("tests") or []:
        if t.get("status") != "pass":
            ids = t.get("checks") or list(dict.fromkeys(_CHK.findall(t.get("message") or "")))
            for c in ids:
                tests_by.setdefault(c, []).append(t)
            if not ids:
                loose.append(t)
    tri_by: dict[str, list[dict]] = {}
    for a in tri.get("analyses") or []:
        for c in dict.fromkeys(_CHK.findall(a.get("failure") or "")):
            tri_by.setdefault(c, []).append(a)
    rules_by: dict[str, list[dict]] = {}
    for r in rtm:
        for c in r.get("checks") or []:
            rules_by.setdefault(c, []).append(r)
    fchecks = fm.get("checks") or {}
    out = []
    for cid in sorted(set(detail) | set(tests_by), key=lambda x: int(re.sub(r"\D", "", x) or 0)):
        d = detail.get(cid) or {}
        status = d.get("status")
        formal = (fchecks.get(cid) or {}).get("status") or d.get("formal")
        failed_tests = tests_by.get(cid, [])
        if status != "FAIL" and formal != "CEX" and not failed_tests:
            continue
        rules = []
        for r in rules_by.get(cid, []):
            quotes = [sent.get(f"{r.get('doc')}|{s}") or sent.get(s) or "" for s in r.get("sentences") or []]
            rules.append({"rule": r["rule"], "statement": r.get("statement", ""), "doc": r.get("doc"),
                          "section": r.get("section"), "quotes": [q for q in quotes if q][:3]})
        analyses = tri_by.get(cid, [])
        verdict = analyses[0].get("most_likely") if analyses else None
        traces = [t for t in (fchecks.get(cid) or {}).get("traces") or [] if (root / t).is_file()]
        out.append({"check": cid, "title": (titles.get(cid) or {}).get("title", ""),
                    "kind": (titles.get(cid) or {}).get("kind", ""), "status": status, "formal": formal,
                    "fails": d.get("fails"), "tests": [{"name": t["name"], "message": t.get("message", ""),
                                                       "failed_in": t.get("failed_in") or []} for t in failed_tests],
                    "cause": verdict, "cause_text": CAUSE.get(verdict, (verdict, verdict)) if verdict else None,
                    "analysis": analyses[0] if analyses else None, "rules": rules, "traces": traces})
    if loose:
        out.append({"check": "–", "title": "failing tests that name no check", "kind": "", "status": "FAIL",
                    "formal": None, "fails": None, "cause": None, "cause_text": None, "analysis": None, "rules": [],
                    "traces": [], "tests": [{"name": t["name"], "message": t.get("message", ""),
                                             "failed_in": t.get("failed_in") or []} for t in loose]})
    return out


# ------------------------------------------------------------------------------------------- 28.3
def coverage_gaps(root: Path) -> dict:
    """The uncovered points of results.json (after the points proven unreachable were taken out) and the
    proven points of unr.json (first configuration), by metric."""
    w = root / "work"
    cov = ((_read(w / "results.json") or {}).get("coverage")) or {}
    gaps = [dict(g, rtl=rtl_file(root, g["file"])) for g in cov.get("uncovered") or []]
    unr = _read(w / "unr.json") or {}
    proven: dict[str, list[dict]] = {}
    for kind in ("branches", "expressions"):
        cfgs = unr.get(kind) or {}
        first = next(iter(cfgs.values()), {}) if isinstance(cfgs, dict) else {}
        for inst, f, line, _col, what in (first.get("proven") or [])[:400]:
            proven.setdefault(kind, []).append({"instance": inst, "file": f, "line": line, "what": what,
                                                "rtl": rtl_file(root, f)})
    bits = next(iter((unr.get("configs") or {}).values()), {}).get("proven") or {}
    return {"metrics": {k: v for k, v in (cov.get("metrics") or {}).items() if isinstance(v, dict)},
            "uncovered": gaps, "proven": proven, "proven_toggle": bits, "unr": cov.get("unr") or {}}


def rtl_file(root: Path, name: str) -> str | None:
    """The path (relative to the design) of a source file named by its base name in the coverage data: the RTL,
    or the verification sources (the functional coverage module nnc_cov.sv)."""
    if not name:
        return None
    for base in (root / "rtl", root / "verif"):
        if base.is_dir():
            hit = next((p for p in sorted(base.rglob(Path(name).name)) if p.is_file()), None)
            if hit:
                return hit.relative_to(root).as_posix()
    return None


# ------------------------------------------------------------------------------------------- 28.4
def _n(by: dict, k: str) -> int:
    return int((by or {}).get(k) or 0)


def summary(root: Path) -> dict | None:
    """A few sentences from report.json (and results.json), in English and Vietnamese. Every number comes
    from the files; nothing is written by an agent."""
    w = root / "work"
    rep = _read(w / "report.json")
    if not rep:
        return None
    en, vi = [], []
    sim = rep.get("simulation") or {}
    tests = sim.get("tests") or {}
    if tests:
        p, total = int(tests.get("pass") or 0), sum(int(v or 0) for v in tests.values())
        en.append(f"{p}/{total} tests pass" + ("" if p == total else f", {total - p} fail"))
        vi.append(f"{p}/{total} test qua" + ("" if p == total else f", {total - p} test lỗi"))
    by = (rep.get("checks") or {}).get("by_status") or {}
    if by:
        tot = sum(by.values())
        en.append(f"{_n(by, 'PASS')} of {tot} checks pass" + (f", {_n(by, 'FAIL')} fail" if _n(by, "FAIL") else ""))
        vi.append(f"{_n(by, 'PASS')}/{tot} check đạt" + (f", {_n(by, 'FAIL')} check lỗi" if _n(by, "FAIL") else ""))
    fb = (rep.get("formal") or {}).get("by_status") or {}
    if fb:
        parts_en = [f"{_n(fb, 'PROVEN')} properties proven"]
        parts_vi = [f"{_n(fb, 'PROVEN')} tính chất được chứng minh"]
        for k, e, v in (("CEX", "with a counterexample", "có phản ví dụ"), ("TIMEOUT", "timed out", "hết giờ"),
                        ("BOUNDED", "hold up to the depth only", "chỉ đúng tới độ sâu đã xét"),
                        ("VACUOUS", "vacuous", "rỗng (không bao giờ được kích hoạt)")):
            if _n(fb, k):
                parts_en.append(f"{_n(fb, k)} {e}")
                parts_vi.append(f"{_n(fb, k)} {v}")
        en.append(", ".join(parts_en))
        vi.append(", ".join(parts_vi))
    cov = ((_read(w / "results.json") or {}).get("coverage") or {}).get("metrics") or {}
    shown = [(k, v["percent"]) for k, v in cov.items() if isinstance(v, dict) and v.get("percent") is not None
             and k in ("line", "block", "expression", "toggle")]
    if shown:
        en.append("coverage " + ", ".join(f"{k} {p:g} %" for k, p in shown))
        vi.append("coverage " + ", ".join(f"{k} {p:g} %" for k, p in shown))
    mu = rep.get("mutation") or {}
    if mu.get("score") is not None:
        en.append(f"mutation score {mu['score']:g} %")
        vi.append(f"điểm mutation {mu['score']:g} %")
    tri = rep.get("triage") or {}
    head_en = "; ".join(en) + "." if en else "No results yet."
    head_vi = "; ".join(vi) + "." if vi else "Chưa có kết quả."
    if tri.get("clusters"):
        head_en += f" The failures form {tri['clusters']} groups; {tri.get('analysed', 0)} were analysed by the triage."
        head_vi += f" Các lỗi gom thành {tri['clusters']} nhóm; triage đã phân tích {tri.get('analysed', 0)} nhóm."
    unrev = rep.get("unreviewed_gates") or []
    g4 = next((g for g in rep.get("gates") or [] if g.get("gate") == "G4_signoff"), {})
    try:
        n = len(untested_lines(untested(root)))
    except Exception:  # noqa: BLE001 - the rest of the summary stands
        n = 0
    if n:
        head_en += f" Not verified: {n} item(s) the results do not cover (see Not verified)."
        head_vi += f" Chưa kiểm: {n} mục mà kết quả trên không bao gồm (xem mục Not verified)."
    if unrev:
        head_en += f" UNREVIEWED: gates {', '.join(unrev)} were bypassed, so these results are not a review."
        head_vi += f" UNREVIEWED: bỏ qua gate {', '.join(unrev)}, nên đây chưa phải kết quả đã duyệt."
    if g4.get("state") != "APPROVED":
        head_en += " Not signed off (G4 needs a hardware designer)."
        head_vi += " Chưa ký G4 (cần người thiết kế phần cứng)."
    return {"en": head_en, "vi": head_vi}


# ------------------------------------------------------------------------------------------- 28.5
def parse_vcd(text: str, max_time: int | None = None) -> dict:
    """Signals of a VCD file: {"signals": [{name, width, changes: [(time, value)]}], "end": last time}. Only the
    variables of the top scope (the ports and the signals the trace names there) are kept."""
    ids: dict[str, list[dict]] = {}
    sigs: list[dict] = []
    depth, t, end, step_id, unit = 0, 0, 0, None, None
    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("$scope"):
            depth += 1
        elif line.startswith("$upscope"):
            depth -= 1
        elif line.startswith("$var"):
            p = line.split()
            if len(p) >= 5 and p[4] == "smt_step":      # Yosys-SMTBMC numbers the solver steps
                step_id = p[3]
            elif len(p) >= 5 and depth == 1 and p[1] in ("wire", "reg", "logic", "integer", "parameter"):
                s = {"name": p[4] + ("" if len(p) < 7 or p[5] == "$end" else p[5]), "width": int(p[2]),
                     "changes": []}
                sigs.append(s)
                ids.setdefault(p[3], []).append(s)
        elif line.startswith("#"):
            try:
                t = int(line[1:])
            except ValueError:
                continue
            if max_time is not None and t > max_time:
                break
            end = max(end, t)
        elif line[0] in "01xzXZ" and len(line) > 1:
            for s in ids.get(line[1:], []):
                _change(s, t, line[0])
        elif line[0] in "bB":
            p = line.split()
            if len(p) == 2 and p[1] == step_id and unit is None and t > 0:
                unit = t                                # the time of step 1: the length of one step
            if len(p) == 2:
                for s in ids.get(p[1], []):
                    _change(s, t, p[0][1:])
    return {"signals": sigs, "end": end, "unit": unit or 1}


def _change(s: dict, t: int, v: str) -> None:
    if s["changes"] and s["changes"][-1][0] == t:
        s["changes"][-1] = (t, v)
    elif not s["changes"] or s["changes"][-1][1] != v:
        s["changes"].append((t, v))


def _hex(v: str, width: int) -> str:
    if any(c in v for c in "xXzZ"):
        return v if len(v) <= 6 else "x"
    try:
        n = int(v, 2)
    except ValueError:
        return v
    return f"{n}" if width <= 4 else f"{n:x}"


def vcd_svg(vcd: dict, step: int | None = None, max_signals: int = 80) -> str:
    """A waveform drawing of parse_vcd's result: one row per signal, a line for 1-bit signals, a bus with its
    value (hex above 4 bits) otherwise. `step` marks the time of the failure."""
    unit = vcd.get("unit") or 1
    sigs = [dict(s, changes=[(t / unit, v) for t, v in s["changes"]])
            for s in vcd["signals"] if s["changes"]][:max_signals]
    end = max(int(-(-vcd["end"] // unit)), 1)
    name_w, row, cell = 230, 24, max(18, min(60, 900 // (end + 1)))
    width, height = name_w + cell * (end + 1) + 10, row * (len(sigs) + 1) + 10
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" class="wave" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="ui-monospace,Consolas,monospace" font-size="11">']
    for k in range(end + 1):
        x = name_w + k * cell
        out.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{height}" class="grid"/>'
                   f'<text x="{x + 2}" y="12" class="mute">{k}</text>')
    if step is not None and 0 <= step <= end:
        x = name_w + step * cell
        out.append(f'<rect x="{x}" y="0" width="{cell}" height="{height}" class="hit"/>')
    for i, s in enumerate(sigs):
        y = row * (i + 1) + 4
        name = s["name"] + (f"[{s['width'] - 1}:0]" if s["width"] > 1 and "[" not in s["name"] else "")
        out.append(f'<text x="4" y="{y + 15}" class="ink">{_xml(name[:34])}</text>')
        ch = s["changes"] + [(end + 1, None)]
        for (t0, v), (t1, _v) in zip(ch, ch[1:]):
            x0, x1 = round(name_w + t0 * cell, 1), round(name_w + t1 * cell, 1)
            if s["width"] == 1:
                hi = v == "1"
                yy = y + (4 if hi else 18)
                cls = "sig" if v in "01" else "bad"
                out.append(f'<line x1="{x0}" y1="{yy}" x2="{x1}" y2="{yy}" class="{cls}"/>')
                if t0 > 0:
                    out.append(f'<line x1="{x0}" y1="{y + 4}" x2="{x0}" y2="{y + 18}" class="{cls}"/>')
            else:
                out.append(f'<polygon points="{x0 + 2},{y + 11} {x0 + 5},{y + 4} {x1 - 5},{y + 4} {x1 - 2},{y + 11} '
                           f'{x1 - 5},{y + 18} {x0 + 5},{y + 18}" class="bus"/>')
                label = _hex(v, s["width"])
                if (x1 - x0) >= 7 * len(label) + 8:
                    out.append(f'<text x="{x0 + 7}" y="{y + 15}" class="ink">{_xml(label)}</text>')
    out.append("</svg>")
    return "".join(out)


# ------------------------------------------------------------------------------------------- 31
ADAPT_MARK = "Generated by NNC Pipeline (nnc adapt)"
NO_LEGAL = {"", "not given", "-", "–", "n/a", "see specification"}


def _named(name: str, text: str, flags: int = 0) -> bool:
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", text, flags) is not None


def _port_named(name: str, text: str) -> bool:
    """The port as written, or its core without the direction and bus prefixes and suffixes of the RTL
    (`s_axil_awaddr` -> `awaddr`, `rst_ni` -> `rst`, `i_wr_en` -> `wr_en`), in any case: a specification of a
    bus names the signals of the protocol."""
    if _named(name, text):
        return True
    core = re.sub(r"_(n?i|n?o|io|n)$", "", name)
    core = re.sub(r"^((i|o|io)_|[sm]_[a-z0-9]+_)", "", core)
    return core != name and len(core) >= 3 and _named(core, text, re.I)


def behaviour_text(docs: list[Path]) -> str:
    """The text of the documents that say what the design does: not the interface documents `nnc adapt` writes
    from the RTL (they name every port, and say nothing of its behaviour)."""
    out = []
    for p in docs:
        if p.is_file() and p.suffix.lower() in (".md", ".txt", ".adoc"):
            t = p.read_text(encoding="utf-8", errors="replace")
            if ADAPT_MARK not in t:
                out.append(t)
    return "\n".join(out)


def clock_reset(intake: dict) -> set[str]:
    """Clock and reset inputs found in the netlist by the intake."""
    st = (intake or {}).get("structure") or {}
    return {n for k in ("clocks", "async_resets", "sync_resets") for n in (st.get(k) or {})}


def _legal_values(docs: list[Path], top: str | None) -> dict[str, str]:
    from nnc.contract import extract_interface
    from nnc.ingest import build_index
    out: dict[str, str] = {}
    for p in docs:
        try:
            for q in extract_interface(build_index(p), top=top)["parameters"]:
                out.setdefault(q["name"], q.get("legal") or "")
        except Exception:  # noqa: BLE001 - a document without a port table gives no parameter table either
            continue
    return out


def spec_gaps(docs: list[Path], ports: list[dict], params: list[dict], skip: set[str] = frozenset(),
              top: str | None = None) -> dict | None:
    """31.1: ports of the RTL the specification never names (their behaviour has no rule, so nothing checks it),
    and parameters it never names or gives no legal values for (only the default is run). Clock and reset
    inputs (`skip`) are left out: their role comes from the netlist. Port names are matched as written; parameter
    names in any case (a comment says "the width", the RTL `Width`)."""
    text = behaviour_text(docs)
    if not text.strip():
        return None
    legal = _legal_values(docs, top)
    gp = [{"name": p["name"], "direction": p.get("direction", "")} for p in ports
          if p["name"] not in skip and not _port_named(p["name"], text)]
    gq = []
    for p in params:
        why = []
        if not _named(p["name"], text, re.I):
            why.append("not named")
        if not p.get("enum") and (legal.get(p["name"]) or "").strip().lower() in NO_LEGAL:
            why.append("no legal values")
        if why:
            gq.append({"name": p["name"], "default": p.get("value"), "why": why})
    return {"ports": gp, "parameters": gq}


def _top_file(root: Path, intake: dict) -> str | None:
    col = (intake or {}).get("collect") or {}
    top = col.get("top")
    for f in col.get("files") or []:
        p = root / f
        if top and p.is_file() and re.search(rf"\bmodule\s+{re.escape(top)}\b",
                                            p.read_text(encoding="utf-8", errors="replace")):
            return p.name
    return None


def constant_inputs(root: Path, results: dict | None, intake: dict) -> list[dict] | None:
    """31.2: inputs of the top that no test changed (every toggle point missed: held at one value), or changed
    only in part (some bits never moved), from the toggle coverage of the simulation. None when there is no
    toggle coverage."""
    cov = (results or {}).get("coverage") or {}
    if "toggle" not in (cov.get("metrics") or {}):
        return None
    tf = _top_file(root, intake)
    if not tf:
        return None
    missed: dict[str, int] = {}
    for u in cov.get("uncovered") or []:
        if u.get("metric") == "toggle" and u.get("file") == tf:
            missed[u.get("what", "")] = missed.get(u.get("what", ""), 0) + int(u.get("points") or 1)
    skip = clock_reset(intake)
    out = []
    for p in (intake or {}).get("ports") or []:
        if p.get("direction") != "input" or p["name"] in skip or p["name"] not in missed:
            continue
        w = p.get("width") if isinstance(p.get("width"), int) else None
        of = 2 * w if w else None
        n = missed[p["name"]]
        if of is not None and n > of:
            n = None        # the same point counted once per configuration of a run set: the count is not known
        out.append({"name": p["name"], "width": w, "missed": n, "of": of, "constant": of is not None and n == of})
    return out


def design_docs(root: Path) -> list[Path]:
    """The specification documents of a workspace (not the standards it refers to)."""
    cfg = (_read(root / "nnc_state.json") or {}).get("config") or {}
    return [root / x["file"] for x in cfg.get("documents") or [] if x.get("role") != "standard"]


def untested(root: Path, docs: list[Path] | None = None) -> dict:
    """31.3: what a reader could take for verified and is not: spec_gaps and constant_inputs together."""
    w = root / "work"
    docs = design_docs(root) if docs is None else docs
    intake = _read(w / "intake.json") or {}
    top = ((intake.get("collect") or {}).get("top"))
    results = _read(w / "results.json")
    gaps = spec_gaps(docs, intake.get("ports") or [], intake.get("parameters") or [], clock_reset(intake), top)
    if gaps and results:
        runs = [r.get("params") or {} for r in ((results.get("run_set") or {}).get("runs") or [])]             or [results.get("params") or {}]
        for g in gaps["parameters"]:
            vals = sorted({r[g["name"]] for r in runs if g["name"] in r}, key=str)
            if vals:
                g["ran"] = vals
    inputs = constant_inputs(root, results, intake)
    out = {"spec": gaps, "inputs": inputs}
    from nnc import sweep
    out["config_only"] = sweep.config_only_failures(results)
    out["fixed_width_checks"] = sweep.fixed_width_checks(results)
    contract = _read(w / "contract.json")
    if contract and results and not (root / "run_set.json").exists():
        try:
            from nnc.sim import rtl_files
            prop = sweep.propose(contract, rtl_files(root / "rtl"))
            if prop["swept"]:
                out["sweep"] = prop["swept"]
        except Exception:  # noqa: BLE001 - a proposal is a hint; the rest stands
            pass
    return out


def untested_lines(u: dict | None) -> list[tuple[str, str]]:
    """One (English, Vietnamese) line per item of `untested`."""
    if not u:
        return []
    out = []
    g = u.get("spec") or {}
    if g.get("ports"):
        names = ", ".join(p["name"] for p in g["ports"])
        out.append((f"The specification never names these ports, so their behaviour may be unchecked: {names}.",
                    f"Spec không nhắc tới các port này, nên hành vi của chúng có thể chưa được kiểm: {names}."))
    for p in g.get("parameters") or []:
        en = " and ".join({"not named": "not named in the specification",
                           "no legal values": "no legal values given"}[x] for x in p["why"])
        vi = " và ".join({"not named": "spec không nhắc tới", "no legal values": "không có dải giá trị hợp lệ"}[x]
                         for x in p["why"])
        if p.get("ran"):
            vals = ", ".join(str(v) for v in p["ran"])
            out.append((f"Parameter {p['name']}: {en}; value(s) run: {vals}.",
                        f"Tham số {p['name']}: {vi}; giá trị đã chạy: {vals}."))
        else:
            out.append((f"Parameter {p['name']}: {en}; only the default {p.get('default')} is run.",
                        f"Tham số {p['name']}: {vi}; chỉ chạy giá trị mặc định {p.get('default')}."))
    if u.get("sweep"):
        vals = ", ".join(f"{s['name']}={s['value']}" for s in u["sweep"])
        src = " and ".join(sorted({"the specification" if s["source"] == "specification" else "a check in the RTL"
                                   for s in u["sweep"]}))
        out.append((f"Only the default configuration was simulated; other legal values ({src}): {vals}. "
                    "`nnc params <design> --sweep --write` adds them to a run set (no agent).",
                    f"Chỉ mô phỏng cấu hình mặc định; còn các giá trị hợp lệ khác ({src}): {vals}. "
                    "`nnc params <design> --sweep --write` thêm chúng vào run set (không agent)."))
    fw = u.get("fixed_width_checks") or {}
    if fw:
        checks = sorted({c for v in fw.values() for c in v})
        runs = ", ".join(fw)
        out.append((f"Checks {', '.join(checks)} are written for the default port widths, so they were not checked "
                    f"in {runs} (only the tests were).",
                    f"Các check {', '.join(checks)} được viết cho độ rộng port mặc định, nên không được kiểm ở "
                    f"{runs} (chỉ có test chạy)."))
    for f in u.get("config_only") or []:
        where = "; ".join(f"{lb} ({', '.join(f'{k}={v}' for k, v in p.items()) or (f.get('notes') or {}).get(lb) or 'default parameters'})"
                          for lb, p in f["params"].items())
        out.append((f"Test {f['test']} passes in the default configuration and fails in {where}: the test may "
                    "assume the default configuration, or the RTL is wrong there.",
                    f"Test {f['test']} qua ở cấu hình mặc định nhưng lỗi ở {where}: có thể test giả định cấu hình "
                    "mặc định, hoặc RTL sai ở cấu hình đó."))
    for i in u.get("inputs") or []:
        if i["constant"]:
            out.append((f"Input {i['name']} kept one value in every test: its effect was never exercised.",
                        f"Input {i['name']} giữ một giá trị trong mọi test: tác dụng của nó chưa được kiểm."))
        else:
            n = f"{i['missed']} of {i['of']}" if i.get("missed") and i.get("of") else "some"
            m = f"{i['missed']}/{i['of']}" if i.get("missed") and i.get("of") else "một số"
            out.append((f"Input {i['name']}: {n} bit changes never happened in a test.",
                        f"Input {i['name']}: {m} lần đổi bit chưa xảy ra trong test nào."))
    return out


def _xml(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
