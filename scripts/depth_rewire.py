#!/usr/bin/env python3
"""Depth-optimal local rewiring for a fixed normalized XAG implementation.

Every XOR/NOT output keeps exactly the same formal affine mask, and every AND
keeps its ordered factor masks. Inputs may be replaced by an earlier equivalent
wire. Dead affine gates exposed by rewiring are removed automatically.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERIFY_ROOT = ROOT / "scripts/upstream"
sys.path.insert(0, str(VERIFY_ROOT))
from verify.verify_slp import (  # noqa: E402
    affine_xag, depths, gate_counts, parse_slp, verify_all_inputs,
)


@dataclass
class Gate:
    op: str
    out: str
    args: list[str]
    mask: int


def rewrite(source: Path):
    c = parse_slp(source)
    masks = {x: 1 << (1 + i) for i, x in enumerate(c.inputs)}
    depth = {x: 0 for x in c.inputs}
    gates: list[Gate] = []
    by_mask: dict[int, list[str]] = defaultdict(list)
    for x in c.inputs:
        by_mask[masks[x]].append(x)
    earlier = list(c.inputs)
    and_i = 0
    rewrites = []
    for old in c.ops:
        old_args = [old.a] + ([old.b] if old.b is not None else [])
        if old.kind == "XOR":
            target = masks[old.a] ^ masks[old.b]  # type: ignore[index]
            best = None
            for a in earlier:
                want = target ^ masks[a]
                for b in by_mask.get(want, []):
                    if a == b:
                        continue
                    cand = (max(depth[a], depth[b]), depth[a] + depth[b],
                            max(earlier.index(a), earlier.index(b)), a, b)
                    if best is None or cand < best:
                        best = cand
            assert best is not None
            args = [best[-2], best[-1]]
            masks[old.out] = target
            depth[old.out] = 1 + max(depth[x] for x in args)
        elif old.kind == "NOT":
            target = masks[old.a] ^ 1
            args = [min(by_mask[target ^ 1], key=lambda x: (depth[x], earlier.index(x)))]
            masks[old.out] = target
            depth[old.out] = 1 + depth[args[0]]
        else:
            # Replace factors only by equivalent earlier wires; output remains
            # the next canonical nonlinear atom.
            args = []
            for a in old_args:
                args.append(min(by_mask[masks[a]], key=lambda x: (depth[x], earlier.index(x))))
            and_i += 1
            masks[old.out] = 1 << (8 + and_i)
            depth[old.out] = 1 + max(depth[x] for x in args)
        if args != old_args:
            rewrites.append({"wire": old.out, "op": old.kind,
                             "from": old_args, "to": args,
                             "new_depth": depth[old.out]})
        gates.append(Gate(old.kind, old.out, args, masks[old.out]))
        earlier.append(old.out)
        by_mask[masks[old.out]].append(old.out)

    # Dead-code elimination from named outputs. All 29 ANDs are checked after.
    by_out = {g.out: g for g in gates}
    live = set(c.outputs)
    stack = list(c.outputs)
    while stack:
        x = stack.pop()
        g = by_out.get(x)
        if g:
            for a in g.args:
                if a not in live:
                    live.add(a)
                    stack.append(a)
    kept = [g for g in gates if g.out in live]
    return c, kept, rewrites


def emit(dest: Path, source_circuit, gates):
    mapping = {x: x for x in source_circuit.inputs}
    lines = []
    ti = 0
    for g in gates:
        args = [mapping[a] for a in g.args]
        if g.out in source_circuit.outputs:
            out = g.out
        else:
            ti += 1
            out = f"t{ti}"
        mapping[g.out] = out
        lines.append(f"{g.op} {out} " + " ".join(args))
    header = (
        "# Research Bet 002 exact-mask depth rewiring candidate.\n\n"
        "begin circuit AES-SBOX-FWD-A29-DEPTH-REWIRE\n"
        "Inputs: U0:U7\nOutputs: S0:S7\n"
        f"Internal: t1:t{ti}\nGateSyntax: GateName Output Inputs\nbegin SLP\n"
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(header + "\n".join(lines) + "\nend SLP\nend circuit\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--meta", type=Path, required=True)
    args = ap.parse_args()
    source, gates, rewrites = rewrite(args.source)
    emit(args.out, source, gates)
    cand = parse_slp(args.out)
    verify_all_inputs(cand, max_ands=29)
    assert affine_xag(cand) == affine_xag(source)
    counts = gate_counts(cand)
    assert counts["AND"] == 29
    dep = depths(cand)
    result = {
        "source": str(args.source), "rewrites": len(rewrites),
        "removed_gates": len(source.ops) - len(cand.ops),
        "counts": counts, "depth": dep[0], "and_depth": dep[1],
        "output_depths": dep[2], "output_and_depths": dep[3],
        "sha256": hashlib.sha256(args.out.read_bytes()).hexdigest(),
        "rewrite_log": rewrites,
    }
    args.meta.parent.mkdir(parents=True, exist_ok=True)
    args.meta.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "rewrite_log"}, sort_keys=True))


if __name__ == "__main__":
    main()
