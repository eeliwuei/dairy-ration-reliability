#!/usr/bin/env python3
"""Real-file validation of the standard-library xlsx reader (protocol section 10 item 6).

Run with the SYSTEM python3, which has openpyxl (the research venv does not, and gets no new package):
    python3 -I check_reader.py --out checks/final/reader

The reader under test is the exact source of run_formal.py's read_xlsx and canonical_tables,
executed without importing the rest of the driver. The reference is
openpyxl (read_only, data_only). Both parses are put through the same canonical_tables, then compared
cell by cell: numbers as float equality, strings verbatim, empty cells empty. The canonical sha256 of the
reader's tables is the value run_formal.py asserts before using the data.

This reads the Duplessis file for structure only; no ration is selected or evaluated.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

HOME = Path(__file__).absolute().parent
SHEETS = ("DM", "Minerals")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    import openpyxl

    src = (HOME / "run_formal.py").read_text()
    ns = {}
    exec(compile(src[src.index("def read_xlsx"):src.index("def farm_days")], "run_formal.read_xlsx", "exec"), ns)
    exec(compile(src[src.index("def canonical_tables"):src.index("def plan")], "run_formal.canonical", "exec"), ns)
    consts = {"Path": Path}
    exec(compile(src[src.index("DATA = Path("):src.index("FREEZE_RECORD =")], "run_formal.consts", "exec"), consts)
    data = consts["DATA"]
    if sha(data) != consts["DATA_SHA256"]:
        raise SystemExit("data file sha256 differs from the one in run_formal.py")
    mine = ns["canonical_tables"](ns["read_xlsx"](data, SHEETS))

    wb = openpyxl.load_workbook(data, read_only=True, data_only=True)
    ref_raw = {}
    for s in SHEETS:
        rows = []
        for r in wb[s].iter_rows(values_only=True):
            rows.append([v.isoformat() if isinstance(v, datetime.datetime) else v for v in r])
        ref_raw[s] = rows
    ref = ns["canonical_tables"](ref_raw)

    res = {}
    for s in SHEETS:
        A, B = mine[s], ref[s]
        cells = mism = 0
        for ra, rb in zip(A, B):
            if len(ra) != len(rb):
                mism += 1
                continue
            for x, y in zip(ra, rb):
                cells += 1
                if not (x == y or (x is None and y is None)):
                    mism += 1
        res[s] = dict(rows_incl_header=len(A), rows_reference=len(B), data_rows=len(A) - 1, cells=cells,
                      mismatches=mism, types=sorted({type(v).__name__ for r in A for v in r}))
    blob = json.dumps(mine, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    res["canonical_sha256"] = hashlib.sha256(blob).hexdigest()
    res["data_sha256"] = sha(data)
    res["pass"] = all(res[s]["mismatches"] == 0 and res[s]["rows_incl_header"] == res[s]["rows_reference"]
                      and res[s]["data_rows"] == 340 for s in SHEETS)
    files = json.loads((HOME / "driver_manifest.json").read_text())["driver_files"]
    res["driver_sha256"] = {f: sha(HOME / f) for f in files if (HOME / f).exists()}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "reader_validation.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps({k: res[k] for k in ("pass", "canonical_sha256")} | {s: res[s] for s in SHEETS}))


if __name__ == "__main__":
    main()
