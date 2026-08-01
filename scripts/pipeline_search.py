#!/usr/bin/env python3
"""Apply depth/count/depth rewrites to every minimum-cost output-CSE seed."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import output_cse_search as cse  # noqa: E402
import depth_rewire  # noqa: E402
import count_rewire  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts/upstream"))
from verify.verify_slp import depths, gate_counts, parse_slp, verify_all_inputs  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--trials", type=int, required=True)
    ap.add_argument("--max-output-xor", type=int, default=66)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ledger", type=Path, required=True)
    args = ap.parse_args()
    _, outputs = cse.parse_xag()
    tmp0 = ROOT / "circuits/.pipeline0.slp"
    tmp1 = ROOT / "circuits/.pipeline1.slp"
    tmp2 = ROOT / "circuits/.pipeline2.slp"
    tmp3 = ROOT / "circuits/.pipeline3.slp"
    records = []
    best = None
    for seed in range(args.seed, args.seed + args.trials):
        result = cse.trial(outputs, seed, 0)
        if result[0] > args.max_output_xor:
            continue
        cse.emit(tmp0, seed, result, outputs, balanced=True)
        source, gates, dlog1 = depth_rewire.rewrite(tmp0)
        depth_rewire.emit(tmp1, source, gates)
        source, gates, clog = count_rewire.optimize(tmp1)
        count_rewire.emit(tmp2, source, gates)
        source, gates, dlog2 = depth_rewire.rewrite(tmp2)
        depth_rewire.emit(tmp3, source, gates)
        cand = parse_slp(tmp3)
        counts = gate_counts(cand)
        dep = depths(cand)
        rec = {
            "seed": seed, "initial_output_xor": result[0],
            "XOR": counts["XOR"], "AND": counts["AND"], "NOT": counts["NOT"],
            "depth": dep[0], "and_depth": dep[1], "output_depths": dep[2],
            "first_depth_rewrites": len(dlog1), "count_rewrites": len(clog),
            "second_depth_rewrites": len(dlog2),
            "sha256": hashlib.sha256(tmp3.read_bytes()).hexdigest(),
        }
        records.append(rec)
        key = (rec["XOR"], rec["depth"], sum(rec["output_depths"]))
        if best is None or key < best[0]:
            verify_all_inputs(cand, max_ands=29)
            best = (key, rec, tmp3.read_text())
            print("best", json.dumps(rec, sort_keys=True), flush=True)
    assert best is not None
    args.out.write_text(best[2])
    summary = {
        "seed_start": args.seed, "trials": args.trials,
        "max_output_xor": args.max_output_xor,
        "qualifying_output_networks": len(records), "best": best[1],
        "records": records,
    }
    args.ledger.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "records"}, sort_keys=True))


if __name__ == "__main__":
    main()
