"""Stage functions of the flow and the gated sequence (`nnc flow`).

    ingest -> extract -> review  ==G1==>  contract  ==G2==>  gen-sva, gen-tests  ==G3==>
    sim (+ test-infrastructure repair) -> triage -> mutate -> report  ==G4==> sign-off

Each stage reads and writes files in the design workspace, so any stage can be re-run alone; the
answer cache makes a re-run free when nothing changed. A stage behind a gate refuses to run until
the gate is approved, unless `unreviewed=True`: then the bypassed gates are written into every
artifact and the report is marked UNREVIEWED.
"""
from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from nnc import contract as contract_mod
from nnc import extract as extract_mod
from nnc import closure, formal, gen_cov, gen_env, gen_rtl, gen_sva, gen_tests, mutate, packet, report, review, runset, sim, triage, unr
from nnc.agents.runtime import BudgetExceeded, make_backend
from nnc.ingest import build_index, save_index
from nnc.project import Design, ProjectError
from nnc.simhost import default_host

STAGES = ("ingest", "extract", "review", "contract", "gen-sva", "gen-tests", "gen-env", "gen-rtl", "sim", "cover",
          "triage", "mutate", "formal", "cdc", "report")
# Stages of the design half: run only for a design whose RTL the flow generates (rtl_origin=generated).
DESIGN_STAGES = ("gen-rtl",)
GATE_BEFORE = {"contract": "G1_rules", "gen-rtl": "D1_config", "fix-rtl": "G3_verif_sources",
               "fix-verif": "G2_contract", "gen-sva": "G2_contract", "gen-tests": "G2_contract", "gen-env": "G2_contract",
               "formal": "G3_verif_sources", "sim": "G3_verif_sources", "cdc": "G2_contract",
               "cover": "G3_verif_sources", "triage": "G3_verif_sources", "mutate": "G3_verif_sources", "report": "G3_verif_sources"}


@dataclass
class Options:
    backend: str = "claude"
    unreviewed: bool = False
    extract_model: str = "sonnet"
    review_model: str = "sonnet"
    contract_model: str = "opus"
    sva_model: str = "sonnet"
    tests_model: str = "opus"
    triage_model: str = "opus"
    rtl_model: str = "opus"
    rtl_rounds: int = 3
    workers: int = 4              # parallel agent calls
    jobs: int = field(default_factory=sim.default_jobs)   # parallel tool jobs (simulation, SymbiYosys)
    seed: int = 1
    mutants: int = 12
    repair_rounds: int = 2
    single: bool = False          # ignore run_set.json: one run of the design configuration
    unr: bool = False             # nnc sim --unr: prove uncovered toggle bits unreachable (nnc/unr.py)
    timeout_s: int = 1800
    budget: object = None         # agents.runtime.Budget: cost of the model calls, optional cap (nnc run)
    log: list[str] = field(default_factory=list)

    def say(self, msg: str) -> None:
        self.log.append(msg)
        print(msg, flush=True)


def _read(path: Path) -> dict:
    if not path.is_file():
        raise ProjectError(f"missing {path.name}: run the stage that produces it first")
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def index_path(d: Design, doc: dict) -> Path:
    return d.work / "spec" / f"{extract_mod.stem_of(doc['file'])}.index.json"


def _backend(d: Design, o: Options):
    return make_backend(d.work, o.backend, o.timeout_s, o.budget)


def _logs(d: Design) -> Path:
    return d.work / "logs" / "agents"


def _gate(d: Design, stage: str, o: Options) -> list[str]:
    gate = GATE_BEFORE.get(stage)
    return d.require_gate(gate, o.unreviewed) if gate else []


# ------------------------------------------------------------------------------------------ stages
def stage_ingest(d: Design, o: Options) -> None:
    docs = d.documents()
    if not docs:
        raise ProjectError("no documents registered: use 'nnc doc add <design> <file> --role ip_spec --tag XX'")
    for doc in docs:
        src = d.root / doc["file"]
        idx = build_index(src)
        save_index(idx, index_path(d, doc))
        st = idx["stats"]
        o.say(f"[ingest] {doc['tag']} {src.name}: {st['sections']} sections, {st['sentences']} sentences, "
              f"{st['normative']} normative, {len(idx['tables'])} tables" + (f", {len(idx['warnings'])} warnings" if idx["warnings"] else ""))


def stage_extract(d: Design, o: Options) -> None:
    backend = _backend(d, o)
    for doc in d.rule_documents():
        idx = _read(index_path(d, doc))
        res = extract_mod.extract(idx, backend, _logs(d), prefixes=doc["sections"] or None, skip=doc["skip"] or None,
                                  model=o.extract_model, workers=o.workers, tag=doc["tag"])
        extract_mod.write_outputs(res, d.work, extract_mod.stem_of(doc["file"]))
        o.say(f"[extract] {doc['tag']}: " + extract_mod.summarize(res).replace("\n", " | "))
        if res["extraction"]["errors"]:
            raise ProjectError(f"extraction errors for {doc['file']}: {res['extraction']['errors'][:2]}")


def stage_review(d: Design, o: Options) -> None:
    files = [d.work / f"rules_{extract_mod.stem_of(doc['file'])}.json" for doc in d.rule_documents()]
    rules, sources = review.load_raw_rules(d.work, files)
    backend = _backend(d, o)
    res = review.review(rules, backend, _logs(d), model=o.review_model, workers=o.workers, sources=sources)
    res = review.resolve_questions(res, [_read(index_path(d, doc)) for doc in d.rule_documents()], backend, _logs(d),
                                   model=o.review_model)
    review.write_outputs(res, d.work)
    o.say("[review] " + review.summarize(res).replace("\n", " | "))
    if res["review"]["errors"]:
        raise ProjectError(f"review errors: {res['review']['errors'][:2]}")


def stage_contract(d: Design, o: Options) -> None:
    bypass = _gate(d, "contract", o)
    # the port table comes from the interface document of nnc adapt when there is one (it names the ports of
    # the verified top, a wrapper), else from the IP specification
    ip = (next((x for x in d.documents() if x["role"] == "interface"), None)
          or next((x for x in d.documents() if x["role"] == "ip_spec"), None))
    if ip is None:
        raise ProjectError("no ip_spec document registered")
    top = d.config().get("top")
    if not top:
        raise ProjectError("set the DUT top module: nnc config <design> top=<module>")
    iface = contract_mod.extract_interface(_read(index_path(d, ip)), top=top)
    if _clock_relation(d) == "async":
        iface["clock_relation"] = "async"
    c = contract_mod.plan(_read(d.work / "rules.json"), iface, top, _backend(d, o), _logs(d), model=o.contract_model,
                          unreviewed_gates=bypass)
    contract_mod.write_outputs(c, d.work)
    o.say("[contract] " + contract_mod.summarize(c).replace("\n", " | "))


def stage_gen_sva(d: Design, o: Options) -> None:
    _gate(d, "gen-sva", o)
    contract = _read(d.work / "contract.json")
    rep = gen_sva.generate(contract_mod.selected(contract), _read(d.work / "rules.json"), _backend(d, o), _logs(d),
                           default_host(), d.root / "verif" / "sva", model=o.sva_model, runs=_runs(d, o, contract))
    _write(d.work / "gen_sva.json", rep)
    for m in rep["modules"]:
        o.say(f"[gen-sva] {m['module']}: {len(m['checks'])} checks, {m['status']} after {m['attempts']} attempt(s)"
              + (f" PROBLEMS {m['problems'][:3]} {m['lint_errors'][:300]}" if m["status"] == "failed" else ""))
    cov = gen_cov.generate(contract_mod.selected(_read(d.work / "contract.json")), _read(d.work / "rules.json"), _backend(d, o), _logs(d),
                           default_host(), d.root / "verif" / "sva", model=o.sva_model)
    _write(d.work / "gen_cov.json", cov)
    o.say(f"[gen-sva] {cov['module']}: {len(cov['points'])} functional cover points, {cov['status']} after "
          f"{cov['attempts']} attempt(s)" + (f" PROBLEMS {cov['problems'][:3]} {cov['lint_errors'][:300]}"
                                             if cov["status"] == "failed" else ""))


def verif_name(d: Design) -> str:
    """Name in the verification file names: the design, or the design it was derived from (nnc derive), whose
    approved verification it carries unchanged."""
    return d.config().get("derived_from") or d.name


def test_file(d: Design) -> Path:
    return d.root / "verif" / "tests" / f"test_{verif_name(d)}.py"


def split_mode(d: Design) -> bool:
    """config tests_mode=split: a shared test-bench library plus small test modules (gen_tests)."""
    return str(d.config().get("tests_mode", "")).strip().lower() == "split"


def test_files(d: Design, verif: Path | None = None) -> list[Path]:
    """The generated test module(s), then the coverage-closure modules (one per closure round). `verif`: another
    verification folder of the same layout (the candidate of nnc fix-verif)."""
    tdir = (verif or d.root / "verif") / "tests"
    main = sorted(tdir.glob(f"test_{verif_name(d)}_g*.py")) if split_mode(d) else [tdir / f"test_{verif_name(d)}.py"]
    return main + sorted(tdir.glob(f"test_{verif_name(d)}_cov*.py"))


def tests_base(d: Design) -> Path:
    """The module closure tests import as `base`: the library in split mode, else the test module."""
    return d.root / "verif" / "tests" / f"tb_{verif_name(d)}.py" if split_mode(d) else test_file(d)


def test_map(d: Design) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for f in test_files(d):
        if f.is_file():
            out.update(gen_tests.test_check_map(f.read_text(encoding="utf-8")))
    return out


def _gen_opts(d: Design, o: Options) -> dict:
    """Run options for the test writer: the design configuration plus the run set (configurations to support)."""
    opts = dict(sim.sim_options(d.config()))
    if (d.work / "contract.json").is_file():
        runs = _runs(d, o, _read(d.work / "contract.json"))
        if runs:
            opts["runs"] = runs
    return opts


def stage_gen_tests(d: Design, o: Options) -> None:
    _gate(d, "gen-tests", o)
    if split_mode(d):
        rep = gen_tests.generate_split(contract_mod.selected(_read(d.work / "contract.json")), _read(d.work / "rules.json"),
                                       _backend(d, o), _logs(d), d.root / "verif" / "tests", d.name,
                                       model=o.tests_model, run_opts=_gen_opts(d, o), workers=o.workers)
        _write(d.work / "gen_tests.json", rep)
        o.say(f"[gen-tests] split: library {rep['library']['status']}, "
              + ", ".join(f"{g['file']} {g['status']}" for g in rep["groups"])
              + f"; US${rep['usage']['cost_usd']} in {rep['usage']['calls']} calls"
              + (f" PROBLEMS {rep['problems'][:4]}" if rep["problems"] else ""))
        return
    rep = gen_tests.generate(contract_mod.selected(_read(d.work / "contract.json")), _read(d.work / "rules.json"), _backend(d, o), _logs(d),
                             test_file(d), model=o.tests_model, run_opts=_gen_opts(d, o))
    _write(d.work / "gen_tests.json", rep)
    o.say(f"[gen-tests] {rep['file']}: {rep['status']} after {rep['attempts']} attempt(s)"
          + (f" PROBLEMS {rep['problems'][:4]}" if rep["problems"] else ""))


def _summ_sim(r: dict) -> str:
    if r.get("status") != "ran":
        return f"{r.get('status')}: {r.get('integration', {}).get('issues') or r.get('build_errors', [])[:5]}"
    t: dict[str, int] = {}
    for x in r["tests"]:
        t[x["status"]] = t.get(x["status"], 0) + 1
    a = r["assertions"]
    return (f"tests {t}; assertions {len(a)}: failing {sum(v['fails'] > 0 for v in a.values())}, never hit "
            f"{sum(v['hits'] == 0 for v in a.values())}; line coverage {r['coverage'].get('percent')} %")


def _periods(d: Design) -> dict[str, float]:
    """Design configuration clock_periods ("i_clk_rd=13.7,i_clk_wr=10"; ns, default 10 each)."""
    return sim.parse_periods(d.config().get("clock_periods"))


def _simkw(d: Design) -> dict:
    """Clock periods and run options (defines, plusargs) of the design configuration, for every run."""
    return {"clock_periods": _periods(d), "opts": sim.sim_options(d.config())}


def _scope_frontend(d: Design) -> str:
    """Yosys frontend of the coverage scope: the formal one of the design."""
    return _formal_frontend(d.config())


def _preverified(d: Design) -> list[str]:
    """Config coverage_preverified: modules the designer declares verified elsewhere (comma-separated). The
    report then adds the coverage without their subtrees, next to the coverage of the whole design."""
    return [x.strip() for x in str(d.config().get("coverage_preverified") or "").replace(";", ",").split(",")
            if x.strip()]


CLOCK_RELATIONS = ("sync", "async")


def _clock_relation(d: Design) -> str | None:
    """Design configuration clock_relation: "async" when the clocks of the specification are mutually
    asynchronous (written into the contract interface, so every generator and the simulation see it)."""
    rel = (d.config().get("clock_relation") or "").strip().lower()
    if rel and rel not in CLOCK_RELATIONS:
        raise ProjectError(f"clock_relation must be one of {CLOCK_RELATIONS}, got {rel!r}")
    return rel or None


def stage_sim(d: Design, o: Options) -> None:
    _gate(d, "sim", o)
    contract = _read(d.work / "contract.json")
    res = _regression(d, o, contract, d.root / "rtl")
    o.say("[sim] " + _summ_sim(res))
    for rnd in range(1, o.repair_rounds + 1):
        lib = gen_tests.library_errors(res) if res.get("status") == "ran" else []
        if lib:
            o.say(f"[sim] {len(lib)} test(s) failed inside the helper library nnc_cocotb: a fault of the flow, "
                  f"not of the tests; no repair attempted. First: {lib[0][:300]}")
            break
        errs = gen_tests.infrastructure_errors(res) if res.get("status") == "ran" else []
        errs = [e for e in errs if not e.startswith("test_cov_")]      # closure modules are not repaired here
        if not errs:
            break
        o.say(f"[sim] {len(errs)} test(s) raised Python errors in the test code; repair round {rnd} (no RTL, no failed checks sent)")
        if split_mode(d):
            owner = {}
            for f in test_files(d):
                if f.is_file() and "_cov" not in f.stem:
                    owner.update({n: f.name for n in gen_tests.test_check_map(f.read_text(encoding="utf-8"))})
            bad = {e.split(":")[0] for e in errs}
            pairs = [(gen_tests.error_module(t, owner, f"tb_{verif_name(d)}.py"), e) for t in res["tests"]
                     for e in errs if t["name"] in bad and e.startswith(t["name"] + ":")]
            rep = gen_tests.repair_split(contract_mod.selected(contract), _read(d.work / "rules.json"), _backend(d, o),
                                         _logs(d), d.root / "verif" / "tests", d.name, pairs, model=o.tests_model,
                                         round_no=rnd, run_opts=_gen_opts(d, o))
        else:
            rep = gen_tests.repair(contract_mod.selected(contract), _read(d.work / "rules.json"), _backend(d, o), _logs(d), test_file(d), errs,
                                   model=o.tests_model, round_no=rnd, run_opts=_gen_opts(d, o))
        o.say(f"[sim] repair: {rep['status']}")
        res = _regression(d, o, contract, d.root / "rtl")
        o.say("[sim] " + _summ_sim(res))
    _save_sim(d, res)


def _write_kit(d: Design, contract: dict, params: dict | None, kw: dict | None = None,
               run_set: dict | None = None) -> None:
    """designs/<ip>/sim/: Makefile and inputs that reproduce the regression without NNC (the primary run
    of a run set), and sim/configs/<config>/ for the other configurations of the run set."""
    kw = kw or _simkw(d)
    rtl, sva = sim.rtl_files(d.root / "rtl"), sim.checker_files(d.root / "verif" / "sva")
    kit = sim.kit_files(contract, rtl, sva, test_files(d), params if params is not None else sim.param_values(contract),
                        kw["clock_periods"], kw["opts"])
    configs = d.root / "sim" / "configs"
    if configs.is_dir():
        shutil.rmtree(configs)          # configurations removed from the run set must not stay in the kit
    if run_set and run_set.get("runs"):
        kit.update(sim.config_kit_files(contract, rtl, sva, test_files(d), run_set["runs"], run_set["primary"]))
    for rel, text in kit.items():
        p = d.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))


def write_kit(d: Design) -> list[str]:
    """`nnc kit`: rewrite designs/<ip>/sim/ from the recorded results (work/results.json) and the approved
    sources, without simulating. Returns the files written, relative to the design."""
    for need in (d.work / "contract.json", d.work / "results.json"):
        if not need.is_file():
            raise ProjectError(f"{need.relative_to(d.root)} is missing: run 'nnc sim {d.name}' first")
    res = _read(d.work / "results.json")
    prim = _primary(res)
    _write_kit(d, _read(d.work / "contract.json"), res.get("params"),
               prim and {"clock_periods": prim["clock_periods"], "opts": prim["opts"]}, res.get("run_set"))
    return sorted(p.relative_to(d.root).as_posix() for p in (d.root / "sim").rglob("*")
                  if p.is_file() and p.suffix in (".sv", ".json", ".py", ".tsv", "") and "sim_build" not in p.parts
                  and p.name not in ("sim.log", "results.xml"))


def _save_sim(d: Design, res: dict) -> None:
    if (d.work / "contract.json").is_file():
        prim = _primary(res)
        _write_kit(d, _read(d.work / "contract.json"), res.get("params"),
                   prim and {"clock_periods": prim["clock_periods"], "opts": prim["opts"]}, res.get("run_set"))
    res["unreviewed_gates"] = d.require_gate("G3_verif_sources", True)
    logs = _run_logs(res)
    detail = res.pop("runs_detail", None)
    runs_dir = d.work / "runs"
    for old in runs_dir.glob("*.json") if runs_dir.is_dir() else []:
        old.unlink()
    for r in detail or []:
        _write(runs_dir / f"{r['label']}.json", {**runset.summary(r), "result": runset.primary_result(r)})
    _write(d.work / "results.json", res)
    _copy_logs(logs, d.work / "sim" / "sim.log", d.work / "sim" / "runs")


def _run_logs(res: dict) -> list[tuple[str, Path]]:
    """(label, sim.log) of every run, primary first; label "" for a single run."""
    out = Path(res.pop("out_dir", "")) if res.get("out_dir") else None
    if res.get("runs_detail"):
        return [(r["label"], Path(r["log"])) for r in res["runs_detail"]]
    return [("", out / "sim.log")] if out else []


def _copy_logs(logs: list[tuple[str, Path]], primary: Path, runs_dir: Path) -> None:
    """The primary log at `primary` (as for a single run), every run's log in runs_dir/<label>.log."""
    for old in runs_dir.glob("*.log") if runs_dir.is_dir() else []:
        old.unlink()
    for i, (label, log) in enumerate(logs):
        if not log.is_file():
            continue
        text = log.read_text(encoding="utf-8", errors="replace")
        if i == 0:
            primary.parent.mkdir(parents=True, exist_ok=True)
            primary.write_text(text, encoding="utf-8")
        if label:
            runs_dir.mkdir(parents=True, exist_ok=True)
            (runs_dir / f"{label}.log").write_text(text, encoding="utf-8")


def run_set_path(d: Design) -> Path:
    return d.root / runset.FILE


def _runs(d: Design, o: Options, contract: dict) -> list[dict] | None:
    """The runs of designs/<ip>/run_set.json, or None for one run of the design configuration."""
    if o.single or not run_set_path(d).is_file():
        return None
    try:
        return runset.load(run_set_path(d), contract, d.config())
    except runset.RunSetError as e:
        raise ProjectError(str(e)) from e


def _regression(d: Design, o: Options, contract: dict, rtl_dir: Path, verif: Path | None = None) -> dict:
    """The regression on rtl_dir: every run of the run set (merged), else one run with --seed. `verif`: another
    verification folder (default designs/<ip>/verif)."""
    runs = _runs(d, o, contract)
    sva = (verif or d.root / "verif") / "sva"
    hook = _unr_hook(d, o, contract, rtl_dir)
    if runs is None:
        return sim.run(default_host(), contract, rtl_dir, sva, test_files(d, verif), seed=o.seed,
                       frontend=_scope_frontend(d), preverified=_preverified(d), unr=hook, **_simkw(d))
    o.say(f"[sim] run set: {len(runs)} run(s) in {len({r['config'] for r in runs})} configuration(s): "
          + ", ".join(r["label"] for r in runs))
    return runset.run(default_host(), contract, rtl_dir, sva, test_files(d, verif), runs, parallel=o.jobs,
                      frontend=_scope_frontend(d), preverified=_preverified(d), unr=hook)


def _unr_cut(d: Design) -> dict | None:
    """Config unr_cut: modules (comma-separated) that Yosys reads only with the formal macros
    (formal_defines), such as a simulation-only synchronizer model; the proofs free their outputs."""
    cfg = d.config()
    mods = [m.strip() for m in str(cfg.get("unr_cut") or "").replace(";", ",").split(",") if m.strip()]
    if not mods:
        return None
    defs = _formal_defines(cfg)
    return {"modules": mods, "defines": defs}


def _unr_hook(d: Design, o: Options, contract: dict, rtl_dir: Path):
    """Bits proven unreachable (work/unr.json) for the design's own RTL; with o.unr, prove the new candidates.
    Never for another RTL (mutants, repairs): the record is keyed by the RTL hash anyway. A failure of the
    proof step is reported and leaves the coverage as without it."""
    if rtl_dir.resolve() != (d.root / "rtl").resolve():
        return None

    def hook(dat: Path, names: list[str], scope: dict | None, confs: list[dict]):
        try:
            return unr.apply(d.work, default_host() if o.unr else None, contract, rtl_dir, dat, names, scope, confs,
                             _scope_frontend(d), prove=o.unr, parallel=o.jobs, say=o.say, cut=_unr_cut(d))
        except Exception as e:          # noqa: BLE001 - the proofs never change a test result
            o.say(f"[unr] not applied: {type(e).__name__}: {e}")
            return scope, {"status": f"error: {type(e).__name__}: {e}"[:300]}
    return hook


def _primary(res: dict | None) -> dict | None:
    """Settings of the primary run of a run-set result (None for a single run)."""
    rs = (res or {}).get("run_set")
    return next((r for r in rs["runs"] if r["label"] == rs["primary"]), None) if rs else None


def _coverage_line(res: dict) -> str:
    m = (res.get("coverage") or {}).get("metrics") or {}
    return ", ".join(f"{k} {v['percent']} % ({v['hit']}/{v['total']})" for k, v in m.items() if v.get("total")) or "not measured"


def stage_cover(d: Design, o: Options) -> None:
    """Coverage closure towards the designer's target (config coverage_target / coverage_metric /
    coverage_rounds). Without a target it only shows the measured baseline."""
    _gate(d, "cover", o)
    cfg = d.config()
    results = _read(d.work / "results.json")
    o.say(f"[cover] baseline: {_coverage_line(results)}")
    target = cfg.get("coverage_target")
    metric = cfg.get("coverage_metric", "line")
    rounds = int(cfg.get("coverage_rounds", 5))
    pre = _preverified(d)
    # with modules verified elsewhere, the target and the points are those of the rest of the design
    view = (lambda r: closure.without_preverified(r)) if pre and metric != "functional" else (lambda r: r)
    results_all = results
    results = view(results)
    cov = {"metric": metric, "target": float(target) if target not in (None, "") else None,
           "baseline": closure.baseline(results, metric), "rounds": [], "unreachable": [], "dropped": [],
           "prompt_version": closure.PROMPT_VERSION}
    if results is not results_all:
        cov["preverified"] = pre
    prev_path = d.work / "coverage.json"
    if prev_path.is_file():
        prev = _read(prev_path)
        if prev.get("metric") == metric:
            cov.update({k: prev.get(k, []) for k in ("rounds", "unreachable", "dropped")})
            cov["baseline"] = prev.get("baseline") or cov["baseline"]
        elif prev.get("rounds") and re.fullmatch(r"[a-z]+", str(prev.get("metric") or "")):
            # A closure on another metric: keep its record (rounds, tests, unreachable claims) for the reviewer.
            keep = d.work / f"coverage_{prev['metric']}"
            shutil.copyfile(prev_path, keep.with_suffix(".json"))
            if (d.work / "coverage.md").is_file():
                shutil.copyfile(d.work / "coverage.md", keep.with_suffix(".md"))
            o.say(f"[cover] the {prev['metric']} closure is kept in work/{keep.name}.md")

    def finish(status: str, note: str = "") -> None:
        cov["status"] = status
        cov["final"] = closure.baseline(results, metric)
        _write(prev_path, cov)
        points = ({p["id"]: p for p in _read(d.work / "gen_cov.json")["points"]}
                  if (d.work / "gen_cov.json").is_file() else {})
        (d.work / "coverage.md").write_text(closure.to_markdown(cov, view(_read(d.work / "results.json")), points),
                                            encoding="utf-8")
        o.say(f"[cover] {status}{': ' + note if note else ''} -> work/coverage.md")

    if cov["target"] is None:
        return finish("not_requested", f"set a target after reading the baseline: nnc config {d.name} "
                      f"coverage_target=<0-100> coverage_metric=<{'|'.join(closure.METRICS)}>")
    if metric not in closure.METRICS or closure.baseline(results, metric) is None:
        return finish("not_supported", f"metric {metric} is not measured by this simulator run")
    bad = closure.functional_failures(results)
    triage_doc = _read(d.work / "triage.json") if (d.work / "triage.json").is_file() else {}
    known = closure.open_findings(bad, triage_doc)
    if known:
        cov["known_failures"] = known
        o.say(f"[cover] failures already triaged and left open (not blocking): "
              + ", ".join(f"{k['failure']} ({k['verdict']})" for k in known))
    blocking = [b for b in bad if b not in {k["failure"] for k in known}]
    if blocking:
        return finish("stopped_failure", f"functional failures {blocking[:5]} must be resolved first (triage; a "
                      "failure triage judged a fault of the verification (B) is fixed first: nnc fix-verif)")
    contract, rules_doc = contract_mod.selected(_read(d.work / "contract.json")), _read(d.work / "rules.json")
    rtl = sim.rtl_files(d.root / "rtl")
    public = "\n".join((d.root / doc["file"]).read_text(encoding="utf-8", errors="replace") for doc in d.documents()
                       if (d.root / doc["file"]).suffix.lower() in (".md", ".txt"))
    public += json.dumps(contract) + json.dumps(rules_doc)
    private = closure.rtl_private_names(rtl, public)
    backend, usage, no_gain = _backend(d, o), closure.Usage(), 0
    rounds_before = len(cov["rounds"])
    start = len(test_files(d))                      # closure modules already present + 1
    for rnd in range(start, start + rounds):
        cur = closure.baseline(results, metric)
        if cur["percent"] is not None and cur["percent"] >= cov["target"]:
            break
        files: dict[str, Path] = {"contract.json": d.work / "contract.json", "rules.json": d.work / "rules.json"}
        for doc in d.documents():
            files[f"spec/{Path(doc['file']).name}"] = d.root / doc["file"]
        if metric == "functional":          # cover points come from the specification: no RTL needed
            titles = {p["id"]: p for p in _read(d.work / "gen_cov.json")["points"]} if (d.work / "gen_cov.json").is_file() else {}
            for u in (results.get("coverage") or {}).get("uncovered", []):
                if u["metric"] == "functional" and u["what"] in titles:
                    t = titles[u["what"]]
                    u["detail"] = [f"{t['title']}: {t['condition']}"]
            cov_sv = d.root / closure.COVER_FILE
            if cov_sv.is_file():             # verification code: how each point is counted (ROADMAP 33)
                files[closure.COVER_FILE] = cov_sv
        else:
            files.update(sim.rtl_headers(rtl))
            for f in rtl:
                files[f"rtl/{f.name}"] = f
        for f in test_files(d):
            files[f"verif/tests/{f.name}"] = f
        prev_sc = [s for r in cov["rounds"] for s in r.get("scenarios", [])]
        try:
            an = closure.analyse(results, metric, files, backend, _logs(d), rnd, o.triage_model, prev_sc)
        except BudgetExceeded as e:
            cov["usage"] = usage.as_dict()
            return finish("stopped_budget", str(e))
        usage.add(an["result"])
        pts = {p["n"]: p for p in an["points"]}
        for u in an["output"]["unreachable"]:
            cov["unreachable"].append({"round": rnd, "rules": u["rules"], "reason": u["reason"],
                                       "where": [f"{pts[n]['file']}:{pts[n]['line']} {pts[n]['what']}".strip()
                                                 for n in u["points"] if n in pts]})
        keep = []
        for s in an["output"]["scenarios"]:
            lk = closure.leaks(s["stimulus"], private)
            if lk:
                cov["dropped"].append({"round": rnd, "id": s["id"], "leaks": lk})
            else:
                if metric == "functional":
                    s["cover_ids"] = [pts[n]["what"] for n in s["points"] if n in pts]
                keep.append(s)
        entry = {"round": rnd, "scenarios": keep, "tests": []}
        cov["rounds"].append(entry)
        if not keep:
            entry["note"] = "no scenario with legal, specification-level stimulus"
            o.say(f"[cover] round {rnd}: no usable scenario ({len(an['output']['unreachable'])} unreachable claims)")
            break
        cov_code = (files[closure.COVER_FILE].read_text(encoding="utf-8")
                    if closure.COVER_FILE in files else None)
        try:
            code, problems = closure.write_tests(contract, rules_doc, keep, tests_base(d), backend, _logs(d), rnd,
                                                 o.tests_model, usage, run_opts=_gen_opts(d, o), cover_code=cov_code)
        except BudgetExceeded as e:
            entry["note"] = "cost cap reached before the tests were written"
            cov["usage"] = usage.as_dict()
            return finish("stopped_budget", str(e))
        if problems:
            entry["note"] = f"closure module invalid: {problems[:3]}"
            o.say(f"[cover] round {rnd}: {entry['note']}")
            break
        mod = d.root / "verif" / "tests" / f"test_{verif_name(d)}_cov{rnd}.py"
        mod.write_text(code, encoding="utf-8")
        entry["tests"] = sorted(n for n in gen_tests.test_check_map(code))
        res = _regression(d, o, contract, d.root / "rtl")
        o.say(f"[cover] round {rnd}: {len(keep)} scenarios, {len(entry['tests'])} tests -> {_summ_sim(res)}")
        new = closure.baseline(view(res), metric) if res.get("status") == "ran" else None
        entry.update({k: (new or {}).get(k) for k in ("percent", "hit", "total")})
        results = view(res) if res.get("status") == "ran" else results
        _save_sim(d, dict(res))
        fresh = [f for f in closure.functional_failures(res) if f not in {k["failure"] for k in known}]
        if res.get("status") != "ran" or fresh:
            entry["note"] = "functional failure: verification finding, see triage"
            cov["usage"] = usage.as_dict()
            return finish("stopped_failure", f"{fresh[:5]}")
        gained = (new or {}).get("hit", 0) - (cur or {}).get("hit", 0)
        no_gain = no_gain + 1 if gained <= 0 else 0
        if no_gain >= 2:
            entry["note"] = "two rounds without gain"
            break
    cov["usage"] = usage.as_dict()
    fin = closure.baseline(results, metric)
    met = fin and fin["percent"] is not None and fin["percent"] >= cov["target"]
    finish("target_met" if met else "target_unmet",
           f"{metric} {fin and fin['percent']} % for target {cov['target']} %; new modules change verif/: "
           f"approve G3_verif_sources again" if len(cov["rounds"]) > rounds_before else
           f"{metric} {fin and fin['percent']} % for target {cov['target']} %")


def formal_enabled(d: Design) -> bool:
    return str(d.config().get("formal", "")).strip().lower() in ("1", "on", "yes", "true")


def env_file(d: Design) -> Path:
    return d.root / "verif" / "formal" / "nnc_env.sv"


def stage_gen_env(d: Design, o: Options) -> None:
    """Agent A13: the environment's obligations as formal assumptions (verif/formal/nnc_env.sv)."""
    if not formal_enabled(d):
        o.say(f"[gen-env] skipped: formal is off (nnc config {d.name} formal=on)")
        return
    _gate(d, "gen-env", o)
    feedback = None
    if (d.work / "formal_triage.json").is_file() and env_file(d).is_file():
        feedback = [a for a in _read(d.work / "formal_triage.json").get("analyses", [])
                    if a.get("most_likely") == "E_environment_missing"] or None
        if feedback:
            o.say(f"[gen-env] {len(feedback)} counterexample(s) classified E by formal triage are given to A13")
    rep = gen_env.generate(contract_mod.selected(_read(d.work / "contract.json")), _read(d.work / "rules.json"),
                           _backend(d, o), _logs(d), default_host(), env_file(d), model=o.contract_model,
                           feedback=feedback)
    try:  # the record is committed: the file relative to the design, never an absolute path of this machine
        rep["file"] = Path(rep["file"]).resolve().relative_to(d.root.resolve()).as_posix()
    except ValueError:
        rep["file"] = Path(rep["file"]).name
    _write(d.work / "gen_env.json", rep)
    o.say(f"[gen-env] {len(rep['assumptions'])} assumptions, {rep['status']} after {rep['attempts']} attempt(s)"
          + (f" PROBLEMS {rep['problems'][:3]} {rep['lint_errors'][:300]}" if rep["status"] == "failed" else "")
          + " -> verif/formal/nnc_env.sv (review it at G3)")


def _formal_defines(cfg: dict) -> list[str]:
    """Macros of the formal tools (config formal_defines; default: the simulation defines)."""
    return [x.strip() for x in str(cfg.get("formal_defines", ",".join(sim.sim_options(cfg)["defines"])))
            .replace(";", ",").split(",") if x.strip()]


def _formal_frontend(cfg: dict) -> str:
    """How the formal tools read the RTL: "verilog" (Yosys) or "slang" (yosys-slang plugin)."""
    return str(cfg.get("formal_frontend", "verilog")).strip().lower()


def _formal_runs(d: Design, o: Options, contract: dict, tdir: Path | None,
                 only_config: str | None = None, only: set[str] | None = None) -> tuple[dict, int]:
    """SymbiYosys on every formal configuration of the design configuration; the merged result and the
    depth. Counterexample traces are copied to `tdir` (None: not kept). `only_config`: run that formal
    configuration alone (formal-check --config, to split a long rerun over several CI jobs)."""
    cfg = d.config()
    defines = _formal_defines(cfg)
    depth = int(cfg.get("formal_depth", formal.DEFAULT_DEPTH))
    # formal_configs: "all" (every parameter set of the run set, the default when there is one) or "default"
    which = str(cfg.get("formal_configs", "all")).strip().lower()
    confs = formal.formal_configs(_runs(d, o, contract)) if which != "default" else [{"name": "default", "params": {}}]
    if only_config is not None:
        names = [c["name"] for c in confs]
        if only_config not in names:
            raise ProjectError(f"{d.name}: no formal configuration '{only_config}' (configurations: {', '.join(names)})")
        confs = [c for c in confs if c["name"] == only_config]
    per: dict[str, dict] = {}
    for conf in confs:
        r = formal.run(default_host(), contract, d.root / "rtl", d.root / "verif" / "sva", env_file(d),
                       depth=depth, defines=defines, parallel=o.jobs, params=conf["params"],
                       max_depth=int(cfg.get("formal_max_depth", 0) or 0),
                       task_timeout_s=int(cfg.get("formal_timeout", formal.DEFAULT_TIMEOUT_S)),
                       frontend=_formal_frontend(cfg), only=only)
        out = Path(r.pop("out_dir"))
        for cid, v in r["checks"].items():
            for t in v.get("traces", [])[:1]:
                if tdir is None:
                    continue
                tdir.mkdir(parents=True, exist_ok=True)
                dst = tdir / (f"{cid}.vcd" if len(confs) == 1 else f"{cid}_{conf['name']}.vcd")
                dst.write_bytes((out / t).read_bytes())
                v["traces"] = [f"work/formal/{dst.name}"]
        per[conf["name"]] = r
        if len(confs) > 1:
            o.say(f"[formal] {conf['name']} {conf['params'] or '(default parameters)'}: {r['by_status']}")
    return (per[confs[0]["name"]] if len(confs) == 1 else formal.merge_configs(per)), depth


def cdc(d: Design, o: Options, write: bool = True) -> dict:
    """`nnc cdc`: structural clock/reset domain crossing check (nnc/cdc.py) of every parameter set of the run
    set (or the default one), read as formal reads the RTL (formal_frontend, formal_defines). Config
    cdc_async_inputs lists input ports that are asynchronous to every clock when the contract does not say
    so. Writes work/cdc.json and work/cdc.md."""
    from nnc import cdc as cdc_mod
    contract = _read(d.work / "contract.json")
    cfg = d.config()
    confs = formal.formal_configs(_runs(d, o, contract))
    full = [{"name": c["name"], "params": sim.param_values(contract, c["params"])} for c in confs]
    asyncs = [x.strip() for x in str(cfg.get("cdc_async_inputs") or "").replace(";", ",").split(",") if x.strip()]
    for c in full:
        c["async_inputs"] = cdc_mod.async_inputs_for(asyncs, c["params"])
    res = cdc_mod.run(default_host(), contract, sim.rtl_files(d.root / "rtl"), full, _formal_defines(cfg),
                      _formal_frontend(cfg))
    rep = {"design": d.name, "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "frontend": _formal_frontend(cfg), "defines": _formal_defines(cfg), "async_inputs": asyncs,
           "verdict": cdc_mod.verdict([c["result"] for c in res]), "configurations": res}
    if write:
        _write(d.work / "cdc.json", rep)
        (d.work / "cdc.md").write_text(cdc_mod.to_markdown(d.name, res), encoding="utf-8", newline="\n")
    for c in res:
        r = c["result"]
        o.say(f"[cdc] {c['config']}: " + (", ".join(f"{k} {v}" for k, v in r["counts"].items() if v) or "no crossing")
              if r.get("status") == "ok" else f"[cdc] {c['config']}: {r.get('error')}")
    o.say(f"[cdc] verdict {rep['verdict']}" + (" -> work/cdc.md" if write else ""))
    return rep


def formal_check(d: Design, o: Options, only_config: str | None = None,
                 shard: tuple[int, int] | None = None) -> tuple[bool, list[str]]:
    """`nnc formal-check` (CI): run formal again with the recorded configuration, write nothing, and
    compare every check with work/formal.json (formal.compare_recorded). `only_config`: one formal
    configuration, compared with the recorded result of that configuration only."""
    if not formal_enabled(d):
        return True, [f"{d.name}: formal is off; nothing to compare"]
    rec_path = d.work / "formal.json"
    if not rec_path.is_file():
        raise ProjectError(f"{d.name}: work/formal.json is missing: run 'nnc formal {d.name}' first")
    contract = _read(d.work / "contract.json")
    recorded = _read(rec_path)
    only = formal.shard(recorded["checks"], *shard) if shard else None
    got, depth = _formal_runs(d, o, contract, None, only_config, only)
    if only_config is not None:
        recorded, got = formal.one_config(recorded, only_config), formal.one_config(got, only_config)
    if only is not None:
        recorded, got = formal.only_checks(recorded, only), formal.only_checks(got, only)
    fails, notes = formal.compare_recorded(recorded, got)
    part = f" shard {shard[0] + 1}/{shard[1]}: {', '.join(sorted(only))}" if only is not None else ""
    head = (f"{d.name}{' [' + only_config + ']' if only_config else ''}{part}: formal run (depth {depth}) vs recorded: "
            f"{got['by_status']} — "
            + ("SAME OUTCOME" if not fails else "DIFFERENT"))
    return not fails, [head] + [f"  DIFFERENT {x}" for x in fails] + [f"  note {x}" for x in notes]


def stage_formal(d: Design, o: Options) -> None:
    """SymbiYosys on the approved assertions with the approved environment (no agent)."""
    if not formal_enabled(d):
        o.say(f"[formal] skipped: formal is off (nnc config {d.name} formal=on)")
        return
    _gate(d, "formal", o)
    contract = _read(d.work / "contract.json")
    tdir = d.work / "formal"
    if tdir.is_dir():
        for old in tdir.glob("*.vcd"):
            old.unlink()
    res, depth = _formal_runs(d, o, contract, tdir)
    res["unreviewed_gates"] = d.require_gate("G3_verif_sources", True)
    formal.write(d.work, d.name, res, contract)
    o.say(f"[formal] depth {depth}: {res['by_status']} -> work/formal.md")
    traces = {cid: d.root / v["traces"][0] for cid, v in res["checks"].items()
              if v["status"] == "CEX" and v.get("traces") and (d.root / v["traces"][0]).is_file()}
    for stale in (d.work / "formal_triage.json", d.work / "formal_triage.md"):
        if stale.is_file():
            stale.unlink()          # a triage belongs to the counterexamples of this run only
    if traces and str(d.config().get("formal_triage", "on")).lower() not in ("0", "off", "no", "false"):
        files: dict[str, Path] = {"contract.json": d.work / "contract.json", "rules.json": d.work / "rules.json"}
        for doc in d.documents():
            files[f"spec/{Path(doc['file']).name}"] = d.root / doc["file"]
        files.update(sim.rtl_headers(sim.rtl_files(d.root / "rtl")))
        for f in sim.rtl_files(d.root / "rtl"):
            files[f"rtl/{f.name}"] = f
        for f in sorted((d.root / "verif" / "sva").glob("nnc_chk_*.sv")):
            files[f"verif/sva/{f.name}"] = f
        if env_file(d).is_file():
            files["verif/formal/nnc_env.sv"] = env_file(d)
        tri = formal.triage_cex(res, contract, files, traces, _backend(d, o), _logs(d), model=o.triage_model)
        _write(d.work / "formal_triage.json", tri)
        (d.work / "formal_triage.md").write_text(formal.triage_markdown(d.name, tri), encoding="utf-8")
        o.say(f"[formal] triage of {tri['checks']} counterexample(s): "
              + ", ".join(f"{a['check']} {a['most_likely']}" for a in tri["analyses"]) + " -> work/formal_triage.md")


def run_inject(d: Design, o: Options, patch: Path, out: Path, do_triage: bool = True) -> dict:
    """Run the approved checkers and tests on a patched COPY of the RTL (nnc inject) and triage the
    failures. Answers "would the flow catch this bug?" with evidence; rtl/ is never touched. Only NEW
    failures count (a test or check that passes on the unmodified RTL, work/results.json): a failure
    already present in the baseline says nothing about the bug and is not sent to triage."""
    from nnc import inject
    _gate(d, "sim", o)
    contract = _read(d.work / "contract.json")
    out.mkdir(parents=True, exist_ok=True)
    changed = inject.make_copy(d.root / "rtl", patch.read_text(encoding="utf-8"), out / "rtl")
    (out / "injected_bug.diff").write_bytes(patch.read_bytes())
    res = _regression(d, o, contract, out / "rtl")
    o.say(f"[inject] patched {changed} -> {_summ_sim(res)}")
    logs = _run_logs(res)
    res.pop("runs_detail", None)
    res["unreviewed_gates"] = d.require_gate("G3_verif_sources", True)
    _write(out / "results.json", res)
    _copy_logs(logs, out / "sim.log", out / "runs")
    base = mutate.baseline_failures(_read(d.work / "results.json") if (d.work / "results.json").is_file() else None)
    new_tests = [t["name"] for t in res.get("tests", []) if t["status"] == "fail" and t["name"] not in base["tests"]]
    new_checks = [c for c, v in (res.get("assertions") or {}).items() if v["fails"] > 0 and c not in base["checks"]]
    caught = bool(new_tests or new_checks) or res.get("status") != "ran"
    summary = {"patched": changed, "status": res.get("status"), "caught": caught,
               "failing": closure.functional_failures(res), "new_failing": new_tests + new_checks,
               "baseline_failing": sorted(base["tests"] | base["checks"])}
    if do_triage and caught and res.get("status") == "ran":
        files: dict[str, Path] = {"contract.json": d.work / "contract.json", "rules.json": d.work / "rules.json",
                                  "results.json": out / "results.json"}
        if (out / "sim.log").is_file():
            files["sim.log"] = out / "sim.log"
        for f in sorted((out / "runs").glob("*.log")):
            files[f"sim_runs/{f.name}"] = f
        for doc in d.documents():
            files[f"spec/{Path(doc['file']).name}"] = d.root / doc["file"]
        files.update(sim.rtl_headers(sim.rtl_files(out / "rtl")))
        for f in sim.rtl_files(out / "rtl"):
            files[f"rtl/{f.name}"] = f
        for f in sorted((d.root / "verif").rglob("*")):
            if f.is_file() and f.suffix in (".sv", ".py"):
                files[f"verif/{f.relative_to(d.root / 'verif').as_posix()}"] = f
        only_new = {**res, "tests": [t for t in res.get("tests", []) if t["status"] != "fail" or t["name"] in new_tests],
                    "assertions": {c: v for c, v in (res.get("assertions") or {}).items()
                                   if v["fails"] == 0 or c in new_checks}}
        tri = triage.run(only_new, contract, files, _backend(d, o), _logs(d), model=o.triage_model)
        _write(out / "triage.json", tri)
        (out / "triage.md").write_text(triage.to_markdown(tri), encoding="utf-8")
        summary["triage"] = {"clusters": tri["clusters"], "most_likely": [a["most_likely"] for a in tri["analyses"]],
                             "cost_usd": (tri.get("usage") or {}).get("cost_usd")}
        o.say(f"[inject] triage: {tri['clusters']} failure(s) -> {out / 'triage.md'}")
    _write(out / "inject.json", summary)
    o.say(f"[inject] bug {'CAUGHT' if caught else 'NOT CAUGHT'} by the approved verification")
    return summary


def stage_triage(d: Design, o: Options) -> None:
    _gate(d, "triage", o)
    results, contract = _read(d.work / "results.json"), _read(d.work / "contract.json")
    if not triage.clusters(results, contract):
        o.say("[triage] no failure to analyse")
        _write(d.work / "triage.json", {"analyses": [], "clusters": 0})
        return
    files: dict[str, Path] = {"contract.json": d.work / "contract.json", "rules.json": d.work / "rules.json",
                              "results.json": d.work / "results.json"}
    if (d.work / "sim" / "sim.log").is_file():
        files["sim.log"] = d.work / "sim" / "sim.log"
    failed = {lbl for t in results.get("tests", []) for lbl in t.get("failed_in", [])}
    failed |= {lbl for a in (results.get("assertions") or {}).values() for lbl, v in (a.get("runs") or {}).items()
               if v["fails"] > 0}
    for lbl in sorted(failed):                          # logs of the runs that failed (run set)
        if (d.work / "sim" / "runs" / f"{lbl}.log").is_file():
            files[f"sim_runs/{lbl}.log"] = d.work / "sim" / "runs" / f"{lbl}.log"
    for doc in d.documents():
        files[f"spec/{Path(doc['file']).name}"] = d.root / doc["file"]
    files.update(sim.rtl_headers(sim.rtl_files(d.root / "rtl")))
    for f in sim.rtl_files(d.root / "rtl"):
        files[f"rtl/{f.name}"] = f
    for f in sorted((d.root / "verif").rglob("*")):
        if f.is_file() and f.suffix in (".sv", ".py"):
            files[f"verif/{f.relative_to(d.root / 'verif').as_posix()}"] = f
    from nnc.agents.runtime import ReplayMiss
    try:
        tri = triage.run(results, contract, files, _backend(d, o), _logs(d), model=o.triage_model)
    except ReplayMiss:
        # replay never calls an agent: the failures are recorded as not analysed, and the flow goes on (ROADMAP 32)
        n = len(triage.clusters(results, contract))
        tri = {"analyses": [], "clusters": n, "analysed": 0,
               "skipped": "replay: no cached answer for these failures, no agent was called"}
        _write(d.work / "triage.json", tri)
        (d.work / "triage.md").write_text(
            f"# Triage\n\n{n} failure group(s), not analysed: this run used `--backend replay`, which never calls "
            "an agent, and the cache has no answer for these failures. Run the triage with an agent "
            f"(`nnc flow {d.name} --from triage --to triage`, agent cost) or read the failures in work/results.json.\n",
            encoding="utf-8")
        o.say(f"[triage] {n} failure group(s) not analysed: replay has no cached answer")
        return
    _write(d.work / "triage.json", tri)
    (d.work / "triage.md").write_text(triage.to_markdown(tri), encoding="utf-8")
    o.say(f"[triage] {tri['clusters']} failure(s), {len(tri['analyses'])} analysed -> work/triage.md")


def stage_mutate(d: Design, o: Options) -> None:
    _gate(d, "mutate", o)
    baseline = _read(d.work / "results.json") if (d.work / "results.json").is_file() else None
    kw: dict = {**_simkw(d), "sim_seed": o.seed, "baseline": baseline}
    rs = (baseline or {}).get("run_set")
    if rs:      # run set: each mutant runs in the first run that executed its line, against that run's baseline
        runs = []
        for r in rs["runs"]:
            f = d.work / "runs" / f"{r['label']}.json"
            if r["status"] == "ran" and f.is_file():
                runs.append({"label": r["label"], "params": r["overrides"], "opts": r["opts"],
                             "port_widths": r.get("port_widths"),
                             "clock_periods": r["clock_periods"], "seed": r["seed"], "baseline": _read(f)["result"]})
        kw = {"runs": runs}
        o.say(f"[mutate] run set: {len(runs)} runs; each mutant runs where its line is executed (primary first)")
    res = mutate.run(default_host(), _read(d.work / "contract.json"), d.root / "rtl", d.root / "verif" / "sva",
                     test_files(d), count=o.mutants, seed=o.seed, parallel=o.jobs, **kw)
    if res["count"] and res["not_compiled"] == res["count"]:
        # a one-operator change rarely breaks the build; all of them failing means the simulator host failed
        # (e.g. WSL stopped), and a score of "None" with every mutant "not compiled" would mislead the reader
        raise ProjectError(f"none of the {res['count']} mutants compiled: the simulator host probably failed "
                           "(check with 'nnc doctor'; on Windows 'wsl --shutdown' restarts WSL); "
                           "work/mutation.json was not written")
    ex = res.get("excluded_uncovered") or {}
    o.say(f"[mutate] {res['count']} mutants: killed {res['killed']}, survived {res['survived']}, "
          f"not compiled {res['not_compiled']}; score {res['score']} % (candidates on executed lines only; "
          f"excluded {ex.get('lines', 0)} on unexecuted lines, files with no executed candidate {ex.get('files') or 'none'})")
    threshold = float(d.config().get("mutation_threshold", 85))
    res["threshold"] = threshold
    files: dict[str, Path] = {"contract.json": d.work / "contract.json", "rules.json": d.work / "rules.json"}
    files.update(sim.rtl_headers(sim.rtl_files(d.root / "rtl")))
    for f in sim.rtl_files(d.root / "rtl"):
        files[f"rtl/{f.name}"] = f
    if res.get("runs") and run_set_path(d).is_file():
        files["run_set.json"] = run_set_path(d)
    rules = {r["id"] for r in _read(d.work / "rules.json")["rules"]}
    from nnc.agents.runtime import ReplayMiss
    try:
        res["attribution"] = mutate.attribute(res, files, rules, _backend(d, o), _logs(d), model=o.review_model)
    except ReplayMiss:
        # the score is the simulations'; the attribution to rules is an agent's reading, and replay never calls
        # one: the mutants are kept, the per-rule scores are left empty (ROADMAP 32)
        res["attribution"] = {"mutants": {}, "unknown_ids": [], "skipped": "replay: no cached answer, no agent"}
        o.say("[mutate] attribution to rules skipped: replay has no cached answer for these mutants")
    res["rule_scores"] = mutate.rule_scores(res, threshold)
    weak = [r for r, s in res["rule_scores"].items() if not s["meets_threshold"]]
    _write(d.work / "mutation.json", res)
    o.say(f"[mutate] per-requirement: {len(res['rule_scores'])} rules with attributed mutants, "
          f"{len(weak)} below the {threshold:g} % threshold{': ' + ', '.join(weak[:8]) if weak else ''}")


def fix_verif(d: Design, o: Options, source: str = "sim", rounds: int = 2, run: bool = True) -> dict:
    """`nnc fix-verif`: agent A17 proposes a correction of the verification for the failures triage judged B
    (nnc/fix_verif.py). The candidate goes to work/verif_fix/candidate/verif and, with `run`, is simulated on the
    RTL; verif/ is not touched (see fix_verif_apply)."""
    from nnc import fix_verif as fv
    _gate(d, "fix-verif", o)
    analyses = []
    if source in ("sim", "all") and (d.work / "triage.json").is_file():
        analyses += _read(d.work / "triage.json").get("analyses", [])
    if source in ("formal", "all") and (d.work / "formal_triage.json").is_file():
        analyses += _read(d.work / "formal_triage.json").get("analyses", [])
    rtl = sim.rtl_files(d.root / "rtl")
    modules = {m for f in rtl for m in re.findall(r"^\s*module\s+(\w+)", f.read_text(encoding="utf-8", errors="replace"), re.M)}
    faults = fv.fault_text(analyses, [f.name for f in rtl] + sorted(modules))
    out_dir = d.work / "verif_fix"
    if not faults:
        o.say("[fix-verif] triage judged no failure a fault of the verification (B): nothing to correct")
        return {"status": "nothing", "faults": []}
    verif = d.root / "verif"
    old = {p.relative_to(verif).as_posix(): p.read_text(encoding="utf-8")
           for p in sorted(verif.rglob("*")) if p.is_file() and p.suffix in (".sv", ".py") and "__pycache__" not in p.parts
           and not p.relative_to(verif).as_posix().startswith("formal/")}
    inputs: dict[str, Path] = {"contract.json": d.work / "contract.json", "rules.json": d.work / "rules.json"}
    for doc in d.documents():
        inputs[f"spec/{Path(doc['file']).name}"] = d.root / doc["file"]
    for p in sorted(verif.rglob("*")):
        if p.is_file() and p.suffix in (".sv", ".py") and "__pycache__" not in p.parts:
            inputs[f"verif/{p.relative_to(verif).as_posix()}"] = p
    inputs["verif/tests/nnc_cocotb.py"] = sim.SIMLIB
    if out_dir.is_dir():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    from nnc import kitcheck
    contract = _read(d.work / "contract.json")
    before = _read(d.work / "results.json") if (d.work / "results.json").is_file() else {}

    def summ(r: dict) -> dict:
        oc = kitcheck.outcome(r) if r else {"failing_tests": [], "failing_assertions": [], "tests": [], "assertions": []}
        return {"failing_tests": oc["failing_tests"], "failing_assertions": oc["failing_assertions"],
                "n_tests": len(oc["tests"]), "n_assertions": len(oc["assertions"])}

    cand = out_dir / "candidate" / "verif"
    usage, retry, new, block, warn, answer, changes, history = None, "", {}, [], [], {}, {}, []
    candidate_run = None
    for attempt in range(rounds + 1):
        answer, u = fv.propose(contract["top"], faults, inputs, _backend(d, o), _logs(d), out_dir,
                               forbidden=tuple(d.dut_dirs()), model=o.tests_model, retry=retry, tag=f"r{attempt}")
        if usage is None:
            usage = u
        else:
            usage.merge(u)
        step = fv.changed_files(answer, old)
        trial = {**new, **step}              # cumulative: a later attempt builds on the earlier candidate
        block, warn = fv.weakening(old, trial)
        for path, text in step.items():
            if path.endswith(".py"):
                try:
                    compile(text, path, "exec")
                except SyntaxError as e:
                    block.append(f"{path}: Python syntax error line {e.lineno}: {e.msg}")
        entry = {"attempt": attempt, "files": sorted(step), "refused": block, "not_fixed": answer.get("not_fixed", [])}
        history.append(entry)
        o.say(f"[fix-verif] attempt {attempt}: {len(step)} file(s) changed, {len(answer.get('not_fixed', []))} not fixed, "
              f"{len(block)} refused, {len(warn)} warning(s)")
        if block:
            retry = ("\n\nYOUR PREVIOUS ANSWER WAS REFUSED by the code checks:\n" + "\n".join(f"- {b}" for b in block)
                     + "\nCorrect it without weakening any check.")
            continue
        new = trial
        for c in answer.get("changes", []):
            changes[fv.norm_path(c["file"])] = {"file": fv.norm_path(c["file"]), "faults": c["faults"], "why": c["why"],
                                                "spec_refs": c["spec_refs"]}
        if not new or not run:
            break
        if cand.parent.is_dir():
            shutil.rmtree(cand.parent)
        shutil.copytree(verif, cand, ignore=shutil.ignore_patterns("__pycache__"))
        for path, text in new.items():
            (cand / path).write_bytes(text.encode("utf-8"))
        after = _regression(d, o, contract, d.root / "rtl", cand)
        candidate_run = {"before": summ(before), "after": summ(after)}
        entry["after"] = candidate_run["after"]
        o.say(f"[fix-verif] candidate on the RTL: failing tests {candidate_run['before']['failing_tests']} -> "
              f"{candidate_run['after']['failing_tests']}; failing assertions "
              f"{candidate_run['before']['failing_assertions']} -> {candidate_run['after']['failing_assertions']}")
        left = fv.still_failing(faults, after)
        if not left or attempt == rounds:
            break
        # Feedback is what the verification itself reported (check, count, first time): nothing of the RTL.
        retry = ("\n\nYOUR PREVIOUS CHANGES ARE NOW IN verif/ OF THIS FOLDER and were simulated. These faults "
                 "still fail:\n" + "\n".join(f"- fault {x['id']}: {x['report']}" for x in left)
                 + "\nFind why your change did not take effect and correct it. Return the full content of every file "
                   "you change in this answer.")
        for path in new:                      # the next attempt reads the candidate, not the original
            inputs[f"verif/{path}"] = cand / path
    status = "refused" if block and not new else ("no_change" if not new else "candidate")
    rep = {"status": status, "source": source, "faults": faults, "blocking": block if status == "refused" else [],
           "warnings": fv.weakening(old, new)[1] if new else warn, "not_fixed": answer.get("not_fixed", []),
           "changes": list(changes.values()), "attempts": history, "diff": fv.diff(old, new),
           "usage": usage.as_dict() if usage else {}, "prompt_version": fv.PROMPT_VERSION,
           "date": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if candidate_run:
        rep["candidate_run"] = candidate_run
        rep["still_failing"] = [x["id"] for x in fv.still_failing(faults, {"assertions": {
            k: {"fails": 1} for k in candidate_run["after"]["failing_assertions"]}, "tests": [
            {"name": t, "status": "fail"} for t in candidate_run["after"]["failing_tests"]]})]
    elif status == "candidate":
        cand.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(verif, cand, ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
        for path, text in new.items():
            (cand / path).write_bytes(text.encode("utf-8"))
    _write(out_dir / "verif_fix.json", rep)
    (out_dir / "verif_fix.md").write_text(fv.to_markdown(d.name, rep), encoding="utf-8")
    o.say(f"[fix-verif] {rep['status']} -> work/verif_fix/verif_fix.md"
          + (f"; apply with 'nnc fix-verif {d.name} --apply --by <name>' (G3 must then be approved again)"
             if rep["status"] == "candidate" else ""))
    return rep


def fix_verif_apply(d: Design, by: str) -> list[str]:
    """Copy the reviewed candidate of nnc fix-verif into verif/ and record it in NOTICE.md; G3 becomes STALE."""
    path = d.work / "verif_fix" / "verif_fix.json"
    if not path.is_file():
        raise ProjectError(f"no candidate: run 'nnc fix-verif {d.name}' first")
    rep = _read(path)
    if rep.get("status") != "candidate" or rep.get("blocking"):
        raise ProjectError(f"the last fix-verif result is '{rep.get('status')}', not an applicable candidate")
    if rep.get("applied"):
        raise ProjectError(f"this candidate was already applied by {rep['applied']['by']} at {rep['applied']['at']}")
    cand = d.work / "verif_fix" / "candidate" / "verif"
    files = [c["file"] for c in rep["changes"]]
    for f in files:
        shutil.copyfile(cand / f, d.root / "verif" / f)
    notice = d.root / "NOTICE.md"
    lines = ["", f"## Verification fixes by agent A17 (nnc fix-verif, {rep['date'][:10]}, applied by {by})", ""]
    lines += [f"- `verif/{c['file']}`: NNC verification fix (fix-verif, triage B): {c['why']} "
              f"({', '.join(c['spec_refs'])})" for c in rep["changes"]]
    with notice.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    rep["applied"] = {"by": by, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "files": files}
    _write(path, rep)
    return files


def mutate_equiv(d: Design, o: Options, depth: int | None = None, timeout_s: int = 900, redo: bool = False) -> dict:
    """`nnc mutate-equiv`: formal equivalence of every surviving mutant of work/mutation.json with the RTL
    (nnc/mutequiv.py, no agent). Adds the results to work/mutation.json; kill/survive is not changed.
    The file is written after each mutant, and a later run keeps the conclusions it would compute again
    (same depth and frontend), so an interrupted run resumes; `redo` checks every mutant again."""
    from nnc import mutequiv
    path = d.work / "mutation.json"
    if not path.is_file():
        raise ProjectError(f"work/mutation.json is missing: run 'nnc mutate {d.name}' first")
    mutation = _read(path)
    run_set = (_read(d.work / "results.json") if (d.work / "results.json").is_file() else {}).get("run_set")
    tdir = d.work / "mutation_equiv"
    cfg = d.config()
    depth = depth or int(cfg.get("formal_depth", formal.DEFAULT_DEPTH))

    def save(mut: dict) -> None:
        for m in mut["mutants"]:
            for v in (m.get("equivalence") or {}).get("per_config", {}).values():
                if v.get("trace") and Path(v["trace"]).is_absolute():
                    v["trace"] = Path(v["trace"]).relative_to(d.root).as_posix()
        _write(path, mut)
    mutequiv.run(default_host(), _read(d.work / "contract.json"), d.root / "rtl", mutation, run_set,
                 depth=depth, timeout_s=timeout_s, trace_dir=tdir, say=o.say,
                 frontend=_formal_frontend(cfg), defines=_formal_defines(cfg), redo=redo, save=save)
    save(mutation)
    s = mutation["equivalence"]
    o.say(f"[mutate-equiv] depth {depth}: {s['by_status']}; score without proven-equivalent mutants: "
          f"{s['score_without_equivalent']} % (recorded score {mutation.get('score')} %) -> work/mutation.json")
    return mutation


# ------------------------------------------------------------------------------- design half (RTL)
def _require_generated(d: Design) -> None:
    if not d.rtl_generated():
        raise ProjectError(f"the RTL of {d.name} is delivered, and the flow never writes a delivered RTL; for a design "
                           f"whose RTL the flow generates, set 'nnc config {d.name} rtl_origin=generated'")


def _rtl_inputs(d: Design) -> tuple[dict, dict, dict, list[Path]]:
    contract, rules_doc = _read(d.work / "contract.json"), _read(d.work / "rules.json")
    final = _read(d.work / "final_config.json")
    return contract, rules_doc, final, [d.root / doc["file"] for doc in d.documents()]


def _save_rtl(d: Design, rep: dict, o: Options, label: str) -> None:
    rtl_dir = d.root / "rtl"
    old = sorted(rtl_dir.glob("*.sv"))
    if old:                                   # keep every earlier revision for the reviewer
        n = len([p for p in (d.work / "rtl_history").glob("rev*") if p.is_dir()]) + 1 \
            if (d.work / "rtl_history").is_dir() else 1
        keep = d.work / "rtl_history" / f"rev{n:02d}"
        keep.mkdir(parents=True, exist_ok=True)
        for f in old + [rtl_dir / "filelist.f"]:
            if f.is_file():
                shutil.copyfile(f, keep / f.name)
        if (d.work / "rtl_gen.md").is_file():
            shutil.copyfile(d.work / "rtl_gen.md", keep / "rtl_gen.md")
    gen_rtl.write_rtl(rtl_dir, rep["files"])
    _write(d.work / "rtl_gen.json", gen_rtl.report_json(rep))
    (d.work / "rtl_gen.md").write_text(gen_rtl.to_markdown(rep, d.name, _read(d.work / "rules.json")), encoding="utf-8")
    s = (rep.get("synth") or {}).get("corners", {}).get("tt") or {}
    o.say(f"[{label}] {rep['status']} after {rep['attempts']} attempt(s): {rep['counts']}, "
          f"{len([n for n in rep['files'] if n.endswith('.sv')])} files"
          + (f", area {s.get('area_um2')} um^2 (GF180 TT)" if s else "")
          + f", US${rep['usage'].get('cost_usd', 0):.2f} -> rtl/, work/rtl_gen.md (gate D2_rtl)")


def stage_gen_rtl(d: Design, o: Options) -> None:
    """Agent A15 writes the RTL from the specification, rules, interface and chosen configuration."""
    _require_generated(d)
    _gate(d, "gen-rtl", o)
    contract, rules_doc, final, docs = _rtl_inputs(d)
    rep = gen_rtl.generate(d.root, contract, rules_doc, final, docs, _backend(d, o), _logs(d), default_host(),
                           model=o.rtl_model, rounds=o.rtl_rounds)
    _save_rtl(d, rep, o, "gen-rtl")


def stage_fix_rtl(d: Design, o: Options, source: str = "sim") -> int:
    """Repair the generated RTL from the faults triage judged A (RTL wrong); returns the number of faults.
    `source`: "sim" (work/triage.json), "formal" (work/formal_triage.json) or "all"."""
    _require_generated(d)
    _gate(d, "fix-rtl", o)
    analyses = []
    if source in ("sim", "all"):
        analyses += _read(d.work / "triage.json").get("analyses", [])
    if source in ("formal", "all"):
        analyses += _read(d.work / "formal_triage.json").get("analyses", [])
    fixes = gen_rtl.fault_text(analyses)
    if not fixes:
        o.say("[fix-rtl] triage judged no failure an RTL fault: nothing to repair")
        return 0
    contract, rules_doc, final, docs = _rtl_inputs(d)
    current = {f.name: f.read_text(encoding="utf-8") for f in sim.rtl_files(d.root / "rtl")}
    if (d.root / "rtl" / "filelist.f").is_file():
        current["filelist.f"] = (d.root / "rtl" / "filelist.f").read_text(encoding="utf-8")
    rep = gen_rtl.generate(d.root, contract, rules_doc, final, docs, _backend(d, o), _logs(d), default_host(),
                           model=o.rtl_model, rounds=o.rtl_rounds, current=current, fixes=fixes)
    _save_rtl(d, rep, o, "fix-rtl")
    return len(fixes)


def close_loop(d: Design, o: Options, rounds: int = 3) -> dict:
    """sim -> triage -> fix-rtl until no failure, no RTL fault left, or `rounds` repairs. Every revision is
    kept in work/rtl_history; the loop never edits the verification (a failure judged B or C stops it and
    waits for a person)."""
    _require_generated(d)
    log = []
    for r in range(rounds + 1):
        stage_sim(d, o)
        res = _read(d.work / "results.json")
        fails = [t["name"] for t in res.get("tests", []) if t.get("status") == "fail"] + \
                [k for k, a in (res.get("assertions") or {}).items() if a.get("fails")]
        entry = {"round": r, "failures": len(fails)}
        log.append(entry)
        if not fails:
            o.say(f"[close-loop] round {r}: no failure")
            break
        stage_triage(d, o)
        tri = _read(d.work / "triage.json")
        verdicts = [a.get("most_likely") for a in tri.get("analyses", [])]
        entry["verdicts"] = {v: verdicts.count(v) for v in set(verdicts)}
        if r == rounds:
            o.say(f"[close-loop] round {r}: {len(fails)} failure(s) left, repair budget used")
            break
        if not stage_fix_rtl(d, o):
            o.say(f"[close-loop] round {r}: {len(fails)} failure(s), none judged an RTL fault: a person decides "
                  f"(work/triage.md)")
            break
    _write(d.work / "close_loop.json", {"rounds": log, "at": report_time()})
    return {"rounds": log}


def report_time() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def agent_costs(d: Design) -> dict:
    """Agent cost from the call logs; `failed_usd` is what calls without a usable answer cost (usage limit
    reached mid-answer, timeout, invalid answer): money spent for nothing."""
    total, calls, by_stage, failed, n_failed = 0.0, 0, {}, 0.0, 0
    for f in (d.work / "logs" / "agents").glob("*.json"):
        try:
            rec = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        cost = rec.get("cost_usd") or 0.0
        stage = rec.get("task", "").split("_")[0]
        total += cost
        calls += 1
        by_stage[stage] = round(by_stage.get(stage, 0.0) + cost, 4)
        if rec.get("output") is None or rec.get("error") or rec.get("schema_errors"):
            failed += cost
            n_failed += 1
    return {"total_usd": round(total, 4), "calls": calls, "by_agent": dict(sorted(by_stage.items())),
            "failed_usd": round(failed, 4), "failed_calls": n_failed}


def stage_report(d: Design, o: Options) -> None:
    bypass = d.require_gate("G3_verif_sources", True)
    if not o.unreviewed:
        _gate(d, "report", o)
    contract = _read(d.work / "contract.json")
    results = _read(d.work / "results.json") if (d.work / "results.json").is_file() else None
    mutation = _read(d.work / "mutation.json") if (d.work / "mutation.json").is_file() else None
    tri = _read(d.work / "triage.json") if (d.work / "triage.json").is_file() else None
    tmap = test_map(d)
    clo = _read(d.work / "coverage.json") if (d.work / "coverage.json").is_file() else None
    fv = _read(d.work / "formal.json") if (d.work / "formal.json").is_file() and formal_enabled(d) else None
    cd = _read(d.work / "cdc.json") if (d.work / "cdc.json").is_file() else None
    rep = report.build(d.name, d.status(), _read(d.work / "rules.json"), contract, results, mutation, tri,
                       agent_costs(d), bypass, tmap, clo, fv, cd)
    rep["coverage_closure_other"] = [{k: c.get(k) for k in ("metric", "target", "status", "baseline", "final")}
                                     for c in (_read(p) for p in sorted(d.work.glob("coverage_*.json")))
                                     if c.get("metric") and c.get("metric") != (clo or {}).get("metric")]
    from nnc import readable
    rep["untested"] = readable.untested(d.root)
    report.write(rep, contract, mutation, d.work)
    packet.write(d)
    o.say(f"[report] rules {rep['rules']['by_status']} | checks {rep['checks']['by_status']} -> work/report.md, "
          f"work/review_packet.md (for the G4 reviewer)")


RUNNERS = {"gen-rtl": stage_gen_rtl, "ingest": stage_ingest, "extract": stage_extract, "review": stage_review, "contract": stage_contract,
           "gen-sva": stage_gen_sva, "gen-tests": stage_gen_tests, "gen-env": stage_gen_env, "formal": stage_formal,
           "sim": stage_sim, "cover": stage_cover,
           "triage": stage_triage,
           "mutate": stage_mutate, "cdc": lambda d, o: cdc(d, o), "report": stage_report}


def run_flow(d: Design, o: Options, start: str = "ingest", stop: str = "report") -> str:
    """Run stages in order from start to stop; stop before a stage whose gate is not approved
    (unless unreviewed). Returns the name of the last stage completed."""
    names = STAGES[STAGES.index(start): STAGES.index(stop) + 1]
    done = ""
    for name in names:
        if name in DESIGN_STAGES and not d.rtl_generated():
            continue
        gate = GATE_BEFORE.get(name)
        if gate and not o.unreviewed and not d.gate_approved(gate):
            o.say(f"[flow] stopped before '{name}': {gate} needs review. Read the review sheet, then "
                  f"'nnc gate approve {d.name} {gate} --by <name>' and 'nnc flow {d.name} --from {name}'.")
            return done
        RUNNERS[name](d, o)
        done = name
    return done
