"""Parameter sweep (ROADMAP 32, code only, no agent): which other parameter configurations to simulate.

One simulation elaborates one configuration, so the `generate` branches of other widths are never built: a test
suite can pass at the default and every mutant in those branches survives (c_lzc, phase 30). This module proposes
a run set (`run_set.json`, see nnc/runset.py) with the smallest and a larger legal value of each parameter, one
parameter at a time, the others at their default:

* legal values come from the specification (the contract's parameter table, nnc/params.py), else from a check in
  the RTL itself: an assertion (`ASSERT_INIT(.., Width > 0, ..)`, `assert (W >= 2)`) states what is legal, an
  `if (W < 2) $error(..)` what is not. A parameter with neither is not swept: nothing says which other value is
  legal, and the flow does not guess (it is reported under Not verified, ROADMAP 31);
* the larger value is the largest legal one when it is at most 4 * default + 4; else (or with no upper bound)
  2 * default + 1 (not a power of two: a tree of `generate` levels gets an
  odd leaf), or the next power of two above the default when the specification asks for one;
* at most `limit` configurations besides the default.

The proposal is written only when asked (`nnc params <ip> --sweep --write`) and never over an existing
run_set.json: the run set is the designer's list of what the specification allows.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from nnc import params as params_mod

_CMP = {">": ">", ">=": ">=", "<": "<", "<=": "<=", "==": "=="}
_NEG = {">": "<=", ">=": "<", "<": ">=", "<=": ">", "==": "!="}
_FLIP = {">": "<", ">=": "<=", "<": ">", "<=": ">=", "==": "=="}


def _strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def _conditions(text: str) -> list[tuple[str, bool, str]]:
    """(condition, holds_when_legal, statement) of the checks of the RTL on its own configuration."""
    out = []
    for m in re.finditer(r"`ASSERT_INIT\s*\(\s*\w+\s*,\s*(.+?)\s*(?:,\s*\"[^\"]*\"\s*)?\)\s*(?:\n|;|$)", text):
        out.append((m.group(1), True, m.group(0).strip()))
    for m in re.finditer(r"\bassert\s*(?:final\s*)?\(\s*(.+?)\s*\)\s*(?:else|;)", text):
        out.append((m.group(1), True, m.group(0).strip()))
    for m in re.finditer(r"\bif\s*\(\s*(.+?)\s*\)\s*(?:begin\s*(?::\s*\w+\s*)?)?\$(?:error|fatal)", text):
        out.append((m.group(1), False, m.group(0).strip()))
    return out


def rtl_bounds(files: list[Path], name: str) -> dict:
    """Bounds of parameter `name` stated by checks in the RTL: {min?, max?, why: [statement]}."""
    lo, hi, why = None, None, []
    for f in files:
        text = _strip_comments(f.read_text(encoding="utf-8", errors="replace"))
        for cond, legal, stmt in _conditions(text):
            if legal and cond.strip().strip("()").strip() == name:
                lo = 1 if lo is None else max(lo, 1)   # `ASSERT_INIT(numin_0, NumIn, ..)`: legal when not zero
                why.append(f"{f.name}: {stmt[:120]}")
                continue
            if "||" in cond or "!" in cond.replace("!=", "") or (not legal and "&&" in cond):
                continue                     # one comparison of the parameter, or a conjunction of legal ones
            for part in cond.split("&&"):
                part = part.strip().strip("()").strip()
                m =re.fullmatch(rf"{re.escape(name)}\s*(>=|>|<=|<|==)\s*(\d+)", part)
                if m:
                    op, n = m.group(1), int(m.group(2))
                else:
                    m = re.fullmatch(rf"(\d+)\s*(>=|>|<=|<|==)\s*{re.escape(name)}", part)
                    if not m:
                        continue
                    op, n = _FLIP[m.group(2)], int(m.group(1))
                if not legal:
                    op = _NEG[op]
                if op in (">", ">="):
                    v = n + 1 if op == ">" else n
                    lo = v if lo is None else max(lo, v)
                elif op in ("<", "<="):
                    v = n - 1 if op == "<" else n
                    hi = v if hi is None else min(hi, v)
                elif op == "==":
                    lo = hi = n
                else:
                    continue
                why.append(f"{f.name}: {stmt[:120]}")
    out: dict = {"why": why}
    if lo is not None:
        out["min"] = lo
    if hi is not None:
        out["max"] = hi
    return out


def _bounds(row: dict, values: dict[str, int], files: list[Path]) -> dict | None:
    """{min?, max?, values?, pow2?, source, why} of one parameter, or None when nothing gives legal values."""
    cons = row["constraint"]
    if cons["kind"] == "set":
        return {"values": sorted(cons["values"]), "source": "specification", "why": [cons["text"]]}
    if cons["kind"] == "range":
        out: dict = {"source": "specification", "why": [cons["text"]], "pow2": bool(cons.get("pow2"))}
        for side in ("min", "max"):
            if side in cons:
                try:
                    out[side] = params_mod._value(cons[side], values)
                except Exception:  # noqa: BLE001 - a bound of another parameter that cannot be computed
                    pass
        if "min" in out or "max" in out:
            return out
    rb = rtl_bounds(files, row["name"])
    if "min" in rb or "max" in rb:
        return {**rb, "source": "RTL"}
    decl = bit_declaration(files, row["name"])
    if decl:
        return {"values": [0, 1], "source": "RTL type", "why": [decl]}
    return None


def bit_declaration(files: list[Path], name: str) -> str | None:
    """The declaration of `name` as a one-bit parameter (`parameter bit LockIn = 1'b0`, also `logic`/`reg`
    without a range): its type allows 0 and 1 only, so both are legal values."""
    pat = re.compile(rf"\bparameter\s+(?:bit|logic|reg)\s+{re.escape(name)}\s*=\s*[^,;)\n]+")
    for f in files:
        m = pat.search(_strip_comments(f.read_text(encoding="utf-8", errors="replace")))
        if m:
            return f"{f.name}: {m.group(0).strip()[:120]}"
    return None


def _larger(d: int, b: dict) -> int | None:
    if b.get("max") is not None and d < b["max"] <= 4 * d + 4:
        return b["max"]                      # the largest legal value, when it is not far above the default
    if b.get("pow2"):
        v = 1
        while v <= d:
            v *= 2
    else:
        v = 2 * d + 1
    if b.get("max") is not None:
        v = min(v, b["max"])
    return v if v > d else None


def propose(contract: dict, rtl_files: list[Path], limit: int = 4) -> dict:
    """{configs: [run_set configs, the default first], swept: [...], not_swept: [{name, why}]}."""
    iface = contract["interface"]
    values = params_mod.defaults(iface)
    configs: list[dict] = [{"name": "base", "note": "the default configuration"}]
    swept, not_swept = [], []
    for row in params_mod.table(iface):
        name = row["name"]
        if row.get("derived"):
            continue
        if name not in values:
            not_swept.append({"name": name, "why": f"the default '{row['default']}' is not a number"})
            continue
        d = values[name]
        b = _bounds(row, values, rtl_files)
        if b is None:
            not_swept.append({"name": name, "why": "no legal values in the specification nor a check in the RTL"})
            continue
        if "values" in b:
            picks = [v for v in (b["values"][0], b["values"][-1]) if v != d]
        else:
            small = b.get("min")
            if b.get("pow2") and small is not None:
                p = 1
                while p < small:
                    p *= 2
                small = p
            picks = [v for v in (small, _larger(d, b)) if v is not None and v != d]
        picks = list(dict.fromkeys(picks))
        if not picks:
            not_swept.append({"name": name, "why": f"the default {d} is the only legal value"})
            continue
        for v in picks:
            res = params_mod.check(iface, {name: v})
            if res["errors"]:
                not_swept.append({"name": name, "why": f"{name}={v}: " + "; ".join(res["errors"])})
                continue
            kind = "smallest" if v < d else "larger"
            src = {"specification": "the specification", "RTL type": "the RTL's one-bit type"}.get(
                b["source"], "the RTL's own check")
            configs.append({"name": re.sub(r"[^A-Za-z0-9_.-]", "_", f"{name}_{v}")[:40],
                            "note": f"{name}={v}: {kind} legal value, from {src} ({'; '.join(b['why'])[:200]})",
                            "params": {name: v}})
            swept.append({"name": name, "value": v, "source": b["source"]})
    left = configs[1 + limit:]
    configs = configs[:1 + limit]
    for c in left:
        not_swept.append({"name": next(iter(c["params"])), "why": f"{c['name']}: over the limit of {limit} "
                          "configurations besides the default"})
    return {"configs": configs, "swept": swept[:limit], "not_swept": not_swept}


def run_set_doc(prop: dict) -> dict:
    return {"note": "Proposed by `nnc params --sweep` (ROADMAP 32): the smallest and a larger legal value of each "
                    "parameter, one at a time. Review it: the run set is the list of configurations the "
                    "specification allows.",
            "seeds": [1], "configs": prop["configs"]}


def write(root: Path, prop: dict) -> Path:
    path = root / "run_set.json"
    if path.exists():
        raise FileExistsError(f"{path.name} exists: the sweep does not replace a run set")
    path.write_text(json.dumps(run_set_doc(prop), indent=1) + "\n", encoding="utf-8")
    return path


def fixed_width_checks(results: dict | None) -> dict[str, list[str]]:
    """32.3: checks whose checker is written for the default port widths, per configuration where those widths
    differ (their results there are not counted): {run label: [check]}."""
    rs = (results or {}).get("run_set") or {}
    return {r["label"]: r["fixed_width_checks"] for r in rs.get("runs") or [] if r.get("fixed_width_checks")}


def config_only_failures(results: dict | None) -> list[dict]:
    """32.3: tests that pass in the primary run and fail in another configuration of the run set: either the
    test assumes the default configuration (a width, a depth) or the RTL is wrong in that configuration. Reported,
    never repaired here."""
    rs = (results or {}).get("run_set") or {}
    primary = rs.get("primary")
    if not primary:
        return []
    runs = {r["label"]: r for r in rs.get("runs") or []}
    out = []
    for t in (results or {}).get("tests") or []:
        per = t.get("runs") or {}
        if per.get(primary) != "pass":
            continue
        bad = [lb for lb, st in per.items() if st == "fail"]
        if bad:
            out.append({"test": t["name"], "failed_in": bad,
                        "params": {lb: (runs.get(lb) or {}).get("overrides") or {} for lb in bad},
                        "notes": {lb: (runs.get(lb) or {}).get("note") or "" for lb in bad}})
    return out
