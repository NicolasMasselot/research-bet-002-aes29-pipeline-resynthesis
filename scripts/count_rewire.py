#!/usr/bin/env python3
"""Greedy dead-code-exposing affine rewrites around a fixed 29-AND graph."""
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
UPSTREAM = ROOT / "scripts/upstream"
sys.path.insert(0, str(UPSTREAM))
from verify.verify_slp import (  # noqa: E402
    affine_xag, depths, gate_counts, parse_slp, verify_all_inputs,
)


@dataclass
class Gate:
    op: str
    out: str
    args: list[str]


def masks_of(ops):
    m = {f"U{i}": 1 << (1 + i) for i in range(8)}
    ai = 0
    for g in ops:
        if g.op == "XOR":
            m[g.out] = m[g.args[0]] ^ m[g.args[1]]
        elif g.op == "NOT":
            m[g.out] = m[g.args[0]] ^ 1
        else:
            ai += 1
            m[g.out] = 1 << (8 + ai)
    return m


def dce(ops, roots):
    by = {g.out: g for g in ops}
    live = set(roots)
    stack = list(roots)
    while stack:
        g = by.get(stack.pop())
        if g:
            for a in g.args:
                if a not in live:
                    live.add(a)
                    stack.append(a)
    return [g for g in ops if g.out in live]


def optimize(source: Path):
    c = parse_slp(source)
    ops = [Gate(g.kind, g.out, [g.a] + ([g.b] if g.b is not None else [])) for g in c.ops]
    roots = list(c.outputs)
    log = []
    while True:
        masks = masks_of(ops)
        earlier = list(c.inputs)
        by_mask = defaultdict(list)
        for x in earlier:
            by_mask[masks[x]].append(x)
        best = None
        for gi, g in enumerate(ops):
            target = masks[g.out]
            candidates = []
            if g.op == "XOR":
                seen = set()
                for a in earlier:
                    for b in by_mask.get(target ^ masks[a], []):
                        if a == b:
                            continue
                        pair = tuple(sorted((a, b)))
                        if pair not in seen:
                            seen.add(pair)
                            candidates.append(("XOR", list(pair)))
            elif g.op == "NOT":
                candidates.extend(("NOT", [a]) for a in by_mask.get(target ^ 1, []))
            for op, args in candidates:
                if op == g.op and (args == g.args or (op == "XOR" and set(args) == set(g.args))):
                    continue
                test = [Gate(x.op, x.out, list(x.args)) for x in ops]
                test[gi] = Gate(op, g.out, args)
                live = dce(test, roots)
                counts = Counter(x.op for x in live)
                if counts["AND"] != 29:
                    continue
                gain = len(ops) - len(live)
                if gain <= 0:
                    continue
                candidate = (gain, -max(earlier.index(a) for a in args), gi, op, args, live)
                if best is None or candidate[:2] > best[:2]:
                    best = candidate
            earlier.append(g.out)
            by_mask[target].append(g.out)
        if best is None:
            break
        gain, _, gi, op, args, live = best
        old = ops[gi]
        log.append({"gain": gain, "wire": old.out, "from": [old.op, *old.args],
                    "to": [op, *args]})
        ops = live
    return c, ops, log


def emit(path, source, ops):
    mapping = {x: x for x in source.inputs}
    lines, ti = [], 0
    for g in ops:
        args = [mapping[a] for a in g.args]
        if g.out in source.outputs:
            out = g.out
        else:
            ti += 1
            out = f"t{ti}"
        mapping[g.out] = out
        lines.append(f"{g.op} {out} " + " ".join(args))
    path.write_text(
        "# Research Bet 002 count-rewired candidate.\n\n"
        "begin circuit AES-SBOX-FWD-A29-COUNT-REWIRE\nInputs: U0:U7\nOutputs: S0:S7\n"
        f"Internal: t1:t{ti}\nGateSyntax: GateName Output Inputs\nbegin SLP\n"
        + "\n".join(lines) + "\nend SLP\nend circuit\n"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--meta", type=Path, required=True)
    args = ap.parse_args()
    source, ops, log = optimize(args.source)
    emit(args.out, source, ops)
    c = parse_slp(args.out)
    verify_all_inputs(c, max_ands=29)
    assert affine_xag(c) == affine_xag(source)
    dep = depths(c)
    result = {"source": str(args.source), "iterations": len(log), "log": log,
              "counts": gate_counts(c), "depth": dep[0], "and_depth": dep[1],
              "output_depths": dep[2],
              "sha256": hashlib.sha256(args.out.read_bytes()).hexdigest()}
    args.meta.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
