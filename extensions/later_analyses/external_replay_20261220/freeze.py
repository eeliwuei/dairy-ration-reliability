#!/usr/bin/env python3
"""Freeze record for the external replay (protocol section 10 item 8). No Duplessis data.

    python freeze.py status                      # verify the six checks against the current files; writes nothing
    python freeze.py freeze --protocol P --changelog C
                                                 # verify, generate the formal roots, write FREEZE_RECORD.json

`verify(record)` is also called by run_formal.py before any Duplessis value is read, so the formal run
re-checks every registered result file, not only a pass flag.

The six checks and what passing means:
  deterministic      checks/final/deterministic/<cell>.json, 6 cells, each "pass": true
  statistical        attempt 2 as run (checks/dryrun/stat_independent_*_attempt2.json, total exceed_count 0)
                     plus its reproduction on the final files with the same attempt-2 roots
                     (checks/final/stat/...), every policy's dry_rate identical to the original
  cross_path         checks/final/cross/cross_attempt101.json, "pass": true
  zero_sd            checks/final/dryrun/zero_sd_attempt1.json, "pass": true
  reader             checks/final/reader/reader_validation.json, "pass": true and canonical hash equal to
                     run_formal.TABLES_CANONICAL_SHA256
  analysis_branches  checks/final/test_analyze/test_analyze.json, "passed": true, no branch missing
Every result file under checks/final/ must record driver_sha256 equal to the current driver files.
"""
import argparse
import datetime
import json
import secrets
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
import replay_common as rc  # noqa: E402

FINAL = rc.HOME / "checks" / "final"
ORIG = rc.HOME / "checks" / "dryrun"
FREEZE_RECORD = rc.HOME / "FREEZE_RECORD.json"
FORMAL_ROOTS = rc.HOME / "formal_roots_private.json"
TABLES_CANONICAL_SHA256 = "bdd5d4f64d75b83e15ae14c0864fd8783361b44e382e0517ff3daac297663267"
K_MAIN, K_REST = 10000, 1000


def _load(p):
    return json.loads(Path(p).read_text())


def _rel(p):
    return str(Path(p).absolute().relative_to(rc.HOME))


def collect():
    """Return {check: {"pass": bool, "files": {relpath: sha256}, "problems": [...]}} for the current files."""
    drv = rc.driver_hashes()
    out = {}

    def entry(name, paths, ok_fn, final=True):
        problems, files = [], {}
        for p in paths:
            if not p.exists():
                problems.append(f"missing {_rel(p)}")
                continue
            files[_rel(p)] = rc.sha(p)
            d = _load(p)
            if final and d.get("driver_sha256") != drv:
                problems.append(f"{_rel(p)} was produced by different driver files")
        if not problems:
            problems += ok_fn()
        out[name] = dict(passed=not problems, files=files, problems=problems)

    det = [FINAL / "deterministic" / f"{c}.json" for c in rc.CELLS]
    entry("deterministic", det, lambda: [f"{_rel(p)} not pass" for p in det if _load(p).get("pass") is not True])

    orig = [ORIG / f"stat_independent_{c}_attempt2.json" for c in rc.CELLS]
    rep = [FINAL / "stat" / f"stat_independent_{c}_attempt2.json" for c in rc.CELLS]

    def stat_ok():
        probs = []
        exceed = sum(_load(p)["exceed_count"] for p in orig)
        if exceed != 0:
            probs.append(f"attempt 2 exceed_count total {exceed}")
        for a, b in zip(orig, rep):
            pa, pb = _load(a)["policies"], _load(b)["policies"]
            for pol in rc.POLICIES:
                if pa[pol]["dry_rate"] != pb[pol]["dry_rate"]:
                    probs.append(f"{_rel(b)} {pol} reproduction differs")
        return probs

    problems_orig = [f"missing {_rel(p)}" for p in orig if not p.exists()]
    entry("statistical", rep, stat_ok)
    out["statistical"]["files"].update({_rel(p): rc.sha(p) for p in orig if p.exists()})
    if problems_orig:
        out["statistical"]["problems"] += problems_orig
        out["statistical"]["passed"] = False

    cross = FINAL / "cross" / "cross_attempt101.json"
    entry("cross_path", [cross], lambda: [] if _load(cross).get("pass") is True else ["cross check not pass"])

    zsd = FINAL / "dryrun" / "zero_sd_attempt1.json"
    entry("zero_sd", [zsd], lambda: [] if _load(zsd).get("pass") is True else ["zero-sd check not pass"])

    rd = FINAL / "reader" / "reader_validation.json"
    entry("reader", [rd], lambda: [] if (_load(rd).get("pass") is True and
                                         _load(rd).get("canonical_sha256") == TABLES_CANONICAL_SHA256)
          else ["reader validation not pass or canonical hash differs"])

    ta = FINAL / "test_analyze" / "test_analyze.json"
    entry("analysis_branches", [ta], lambda: [] if (_load(ta).get("passed") is True and not _load(ta).get("missing"))
          else ["analysis branch tests not passed"])
    return out


def verify(rec):
    """Called by run_formal.check_frozen: every registered result file unchanged and every check passing."""
    names = ("deterministic", "statistical", "cross_path", "zero_sd", "reader", "analysis_branches")
    if set(rec.get("checks", {})) != set(names):
        raise SystemExit("freeze record does not list exactly the six checks")
    now = collect()
    for n in names:
        reg = rec["checks"][n]
        if not reg.get("passed"):
            raise SystemExit(f"check {n} not recorded as passed")
        for rel, h in reg["files"].items():
            if rc.sha(rc.HOME / rel) != h:
                raise SystemExit(f"check result file changed after freeze: {rel}")
        if not now[n]["passed"]:
            raise SystemExit(f"check {n} no longer passes on the current files: {now[n]['problems']}")


def make_formal_roots():
    if FORMAL_ROOTS.exists():
        raise FileExistsError("formal roots already exist; never regenerate")
    import dryrun
    used = dryrun.registered_roots()
    for v in _load(dryrun.ROOTS_FILE).values():
        used.update(int(r) for r in v.values())

    def fresh():
        x = secrets.randbits(64)
        while x in used:
            x = secrets.randbits(64)
        used.add(x)
        return x

    roots = {f"{c}::{kind}": fresh() for c in rc.CELLS for kind in ("state", "noise")}
    rc.write_json(FORMAL_ROOTS, roots)
    FORMAL_ROOTS.chmod(0o600)
    return len(used)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=("status", "freeze"))
    ap.add_argument("--protocol", type=Path)
    ap.add_argument("--changelog", type=Path)
    a = ap.parse_args()
    checks = collect()
    print(json.dumps({n: dict(passed=v["passed"], problems=v["problems"]) for n, v in checks.items()}, indent=1))
    if a.task == "status":
        return
    if not all(v["passed"] for v in checks.values()):
        raise SystemExit("not all six checks pass; freeze refused")
    if FREEZE_RECORD.exists():
        raise FileExistsError("FREEZE_RECORD.json already exists")
    n_used = make_formal_roots()
    rec = dict(
        protocol_path=str(a.protocol.absolute()), protocol_sha256=rc.sha(a.protocol),
        changelog_path=str(a.changelog.absolute()), changelog_sha256=rc.sha(a.changelog),
        manifest_sha256=rc.sha(rc.MANIFEST), driver_sha256=rc.driver_hashes(),
        checks={n: dict(passed=v["passed"], files=v["files"]) for n, v in checks.items()},
        formal_roots_path=str(FORMAL_ROOTS), formal_roots_sha256=rc.sha(FORMAL_ROOTS),
        roots_excluded=n_used, tables_canonical_sha256=TABLES_CANONICAL_SHA256,
        K_main=K_MAIN, K_rest=K_REST,
        frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    rc.write_json(FREEZE_RECORD, rec)
    print(json.dumps(dict(frozen=True, record=str(FREEZE_RECORD), record_sha256=rc.sha(FREEZE_RECORD))))


if __name__ == "__main__":
    main()
