#!/usr/bin/env python3
"""Formal external replay (protocol version: see driver_manifest.json). Uses the Duplessis data; refuses to run unless frozen.

Preconditions checked before any Duplessis value is read:
  * the frozen protocol file and its changelog exist and their sha256 equal those in FREEZE_RECORD.json
  * the driver files' sha256 and the manifest's sha256 equal those registered in FREEZE_RECORD.json
  * all six checks of protocol section 10 (deterministic, statistical, cross-path, zero-sd, reader,
    analysis branch tests) are registered as passed, every registered result file is unchanged, and
    every check still passes on the current files (freeze.verify)
  * the formal roots file exists and its sha256 equals the registered one; K for the main comparison >= 5,000

Selection reuse (exact, not an approximation): in arm 1 the decision maker never observes DM,
so for a given d-hat the chosen actions on the common states do not depend on the day's realised
corn DM. Selection is therefore computed once per distinct (d-hat mean, d-hat sd) and reused for
every farm-day sharing it; evaluation is per farm-day. Arms 2 and 3 change observed Ca, P and are
selected per farm-day.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
import replay_common as rc  # noqa: E402

DATA = Path("/path/to/ration_reliability_study/data/restricted_local/"
            "external_duplessis2024_20261220/Raw_data_Duplessis.xlsx")
DATA_SHA256 = "2709508f53b3aba60d80b50dad70bf8b4b7ce98137397b5ac5c8d5410fec4f17"
# canonical hash of the parsed DM and Minerals tables, from the real-file reader validation (protocol section 10 item 6)
TABLES_CANONICAL_SHA256 = "bdd5d4f64d75b83e15ae14c0864fd8783361b44e382e0517ff3daac297663267"
FREEZE_RECORD = rc.HOME / "FREEZE_RECORD.json"
K_MAIN, K_REST = 10000, 1000
SD_H, SD_HMONTH = 0.0145, 0.034
CA_TABLE, P_TABLE = None, None  # licensed table values withheld; fractions of DM


def check_frozen():
    if not FREEZE_RECORD.exists():
        raise SystemExit("protocol not frozen: FREEZE_RECORD.json missing; formal run refused")
    rec = json.loads(FREEZE_RECORD.read_text())
    if rc.sha(Path(rec["protocol_path"])) != rec["protocol_sha256"]:
        raise SystemExit("frozen protocol file changed")
    if rc.sha(Path(rec["changelog_path"])) != rec["changelog_sha256"]:
        raise SystemExit("frozen changelog changed")
    if rc.driver_hashes() != rec["driver_sha256"]:
        raise SystemExit("driver files changed after freeze")
    if rc.sha(rc.MANIFEST) != rec["manifest_sha256"]:
        raise SystemExit("driver manifest changed after freeze")
    import freeze
    if freeze.TABLES_CANONICAL_SHA256 != TABLES_CANONICAL_SHA256 or rec["tables_canonical_sha256"] != TABLES_CANONICAL_SHA256:
        raise SystemExit("canonical table hash disagrees between run_formal.py, freeze.py and the record")
    freeze.verify(rec)  # the six checks of protocol section 10, file by file
    roots_path = Path(rec["formal_roots_path"])
    if rc.sha(roots_path) != rec["formal_roots_sha256"]:
        raise SystemExit("formal roots file changed")
    k_main = int(rec.get("K_main", K_MAIN))
    if k_main < 5000:
        raise SystemExit("K for the main comparison below the protocol floor of 5,000")
    return rec, json.loads(roots_path.read_text()), k_main


def read_xlsx(path, wanted):
    """Minimal standard-library xlsx reader (the frozen venv has no openpyxl).

    Returns {sheet: [row tuples]} with numbers as float and shared/inline strings as str;
    empty cells are None. Only the named sheets are read.
    """
    import re
    import zipfile
    import xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    with zipfile.ZipFile(path) as zf:
        shared = []
        if "xl/sharedStrings.xml" in zf.namelist():
            for si in ET.fromstring(zf.read("xl/sharedStrings.xml")).findall("m:si", ns):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t")))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        target = {r.get("Id"): r.get("Target") for r in rels}
        out = {}
        for s in wb.find("m:sheets", ns):
            name = s.get("name")
            if name not in wanted:
                continue
            t = target[s.get(f"{{{ns['r']}}}id")].lstrip("/")
            t = t if t.startswith("xl/") else "xl/" + t
            table = []
            for row in ET.fromstring(zf.read(t)).iter(f"{{{ns['m']}}}row"):
                cells = {}
                for cell in row.findall("m:c", ns):
                    col = re.match(r"[A-Z]+", cell.get("r")).group(0)
                    idx = 0
                    for ch in col:
                        idx = idx * 26 + ord(ch) - 64
                    typ, v = cell.get("t"), cell.find("m:v", ns)
                    if typ == "s" and v is not None:
                        val = shared[int(v.text)]
                    elif typ == "inlineStr":
                        val = "".join(x.text or "" for x in cell.iter(f"{{{ns['m']}}}t"))
                    elif v is not None and v.text is not None:
                        try:
                            val = float(v.text)
                        except ValueError:
                            val = v.text
                    else:
                        val = None
                    cells[idx - 1] = val
                width = max(cells) + 1 if cells else 0
                table.append(tuple(cells.get(i) for i in range(width)))
            out[name] = table
    missing = set(wanted) - set(out)
    if missing:
        raise ValueError(f"sheets missing: {missing}")
    return out


def farm_days():
    """Corn-silage daily means per protocol section 2 (DM as fraction as fed; Ca, P as fraction of DM)."""
    if rc.sha(DATA) != DATA_SHA256:
        raise SystemExit("Duplessis data file sha256 differs")
    sheets = canonical_tables(read_xlsx(DATA, ("DM", "Minerals")))
    blob = json.dumps(sheets, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if rc.hashlib.sha256(blob).hexdigest() != TABLES_CANONICAL_SHA256:
        raise SystemExit("parsed Duplessis tables differ from the registered canonical hash")
    if len(sheets["DM"]) - 1 != 340 or len(sheets["Minerals"]) - 1 != 340:
        raise SystemExit("Duplessis data row counts differ from 340 / 340")

    def rows(sheet):
        it = iter(sheets[sheet])
        head = [str(h).strip() for h in next(it)]
        return [dict(zip(head, r)) for r in it if r and r[0] is not None]

    def daily(sheet, field, scale):
        acc = {}
        for r in rows(sheet):
            if str(r.get("Sample")).strip().lower() != "corn" or r.get(field) is None:
                continue
            acc.setdefault((int(r["farm"]), int(r["week"]), int(r["day"])), []).append(float(r.get(field)) * scale)
        return {k: float(np.mean(v)) for k, v in acc.items()}

    dm = daily("DM", "DM", 1 / 100)
    ca = daily("Minerals", "Ca", 1 / 1e6)
    p = daily("Minerals", "P", 1 / 1e6)
    if len(dm) != 88:
        raise SystemExit("corn-silage DM farm-day count differs from 88")
    return dm, ca, p


def canonical_tables(sheets):
    """Protocol section 10 item 6: drop all-empty rows, trim trailing empty cells, numbers as float."""
    out = {}
    for name, rows in sheets.items():
        keep = []
        for r in rows:
            r = [float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v for v in r]
            while r and r[-1] is None:
                r.pop()
            if any(v is not None for v in r):
                keep.append(r)
        out[name] = keep
    return out


def plan(dm, ca, p, k_main=K_MAIN, k_rest=K_REST):
    """Every (d-hat code, arm, farm-day) combination of protocol sections 6 and 7."""
    farms = sorted({f for f, _, _ in dm})
    r1 = {f: float(np.mean([v for (g, w, _), v in dm.items() if g == f and w == 1])) for f in farms}
    r2_days = sorted(k for k in dm if k[1] == 2)
    all_days = sorted(dm)
    both = [k for k in all_days if k in ca and k in p]
    shift_ca = CA_TABLE - float(np.mean([ca[k] for k in both]))
    shift_p = P_TABLE - float(np.mean([p[k] for k in both]))
    mult_ca = CA_TABLE / float(np.mean([ca[k] for k in both]))
    mult_p = P_TABLE / float(np.mean([p[k] for k in both]))
    combos = []
    for k in r2_days:
        f = k[0]
        combos += [("H", 1, k, ("farm", r1[f]), SD_H, None, k_main),
                   ("T", 1, k, ("frozen",), "frozen", None, k_main),
                   ("D", 1, k, ("day", dm[k]), 0.0, None, k_main),
                   ("H-frozen", 1, k, ("farm", r1[f]), "frozen", None, k_main),
                   ("H-month", 1, k, ("farm", r1[f]), SD_HMONTH, None, k_rest)]
        if k in ca and k in p:
            combos += [("H", 2, k, ("farm", r1[f]), SD_H, (ca[k], p[k]), k_rest),
                       ("H", 3, k, ("farm", r1[f]), SD_H, (ca[k] + shift_ca, p[k] + shift_p), k_rest),
                       ("H", "3m", k, ("farm", r1[f]), SD_H, (ca[k] * mult_ca, p[k] * mult_p), k_rest)]
    for k in all_days:
        if k[1] == 1:  # T88 on round 1; its round-2 days are the first K_REST draws of the T combos above
            combos.append(("T88", 1, k, ("frozen",), "frozen", None, k_rest))
    meta = dict(farms=farms, round1_mean_dm=r1, n_round2_days=len(r2_days), n_all_days=len(all_days),
                n_arm23_days=len([k for k in r2_days if k in ca and k in p]), shift_additive=(shift_ca, shift_p),
                shift_multiplicative=(mult_ca, mult_p))
    return combos, meta


def execute(c, base, z, dm, ca, p, k_main, k_rest, cell_out):
    """Formal execution path for one cell; also called by the cross-path check with pseudo farm-days."""
    combos, meta = plan(dm, ca, p, k_main, k_rest)
    truth = rc.observe(base)
    noisy_full = rc.noisy_observations(c, truth, z)
    cell_out.mkdir(parents=True, exist_ok=True)
    rc.write_json(cell_out / "plan_meta.json", dict(meta, base_fingerprint=base.fingerprint, k_main=k_main,
                                                    k_rest=k_rest))
    cache = {}

    def subset(n):
        sub = base.reordered(scenario_order=np.arange(n))
        return sub, rc.observe(sub), {m: v[:n] for m, v in noisy_full.items()}

    for code, arm, day, mean_spec, sd_spec, minerals, n in combos:
        fname = cell_out / f"{code}_arm{arm}_f{day[0]}w{day[1]}d{day[2]}.npz"
        if fname.exists():
            continue
        states, tr, noisy = (base, truth, noisy_full) if n == k_main else subset(n)
        corn_mean = None if mean_spec[0] == "frozen" else mean_spec[1]
        corn_sd = None if sd_spec == "frozen" else sd_spec
        m, s = rc.moments(c, corn_mean=corn_mean, corn_sd=corn_sd)
        if minerals is None:
            key = (n, float(m[c.corn]), float(s[c.corn]))
            if key not in cache:
                cache[key] = rc.select(c, tr, noisy, m, s)[:2]
            assign, fb = cache[key]
            test = rc.with_replacement(c, states, f"{code}|arm{arm}|{day}", corn_dm=dm[day])
        else:
            test = rc.with_replacement(c, states, f"{code}|arm{arm}|{day}", corn_dm=dm[day],
                                       corn_ca=minerals[0], corn_p=minerals[1])
            tr2 = rc.observe(test)
            assign, fb, _, _ = rc.select(c, tr2, rc.noisy_observations(c, tr2, z[:n]), m, s)
        np.savez_compressed(fname, **outcomes(c, test, assign, fb, n, k_rest))
    return combos, meta


def outcomes(c, test, assign, fb, n, k_rest):
    """Per-policy saved arrays; non-primary policies keep only the first k_rest draws (nested)."""
    saved = {}
    for pol in rc.POLICIES:
        npol = n if (pol in rc.PRIMARY or n == k_rest) else k_rest
        t = test if npol == n else test.reordered(scenario_order=np.arange(npol))
        a = rc.evaluate(c, t, assign[pol][:npol])
        saved[f"{pol}__failure"] = a["failure"]
        saved[f"{pol}__row_violated"] = a["row_violated"]
        saved[f"{pol}__row_unknown"] = a["row_unknown"]
        saved[f"{pol}__margin"] = a["margin"].astype(np.float32)
        saved[f"{pol}__action"] = assign[pol][:npol].astype(np.int32)
        saved[f"{pol}__fallback"] = fb[pol][:npol]
        saved[f"{pol}__cost"] = c.costs[assign[pol][:npol]].astype(np.float32)
    return saved


def run_cell(identity, roots, k_main, dm, ca, p, out):
    c = rc.load_cell(identity)
    base = c.world.draw(c.RandomStreams(int(roots[f"{identity}::state"])), "test", k_main, 0)
    z = np.random.Generator(np.random.PCG64(int(roots[f"{identity}::noise"]))).standard_normal(
        rc.observe(base).theta.shape)
    cell_out = out / identity
    execute(c, base, z, dm, ca, p, k_main, K_REST, cell_out)
    rc.write_json(cell_out / "DONE.json", dict(identity=identity, n_files=len(list(cell_out.glob("*.npz"))),
                                              driver_sha256=rc.driver_hashes()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--identity", choices=rc.CELLS, required=True)
    ap.add_argument("--out", type=Path, default=rc.HOME / "formal")
    a = ap.parse_args()
    rec, roots, k_main = check_frozen()  # before any Duplessis value is read
    dm, ca, p = farm_days()
    t0 = time.perf_counter()
    run_cell(a.identity, roots, k_main, dm, ca, p, a.out)
    print(json.dumps(dict(identity=a.identity, elapsed_s=round(time.perf_counter() - t0, 1))), flush=True)


if __name__ == "__main__":
    main()
