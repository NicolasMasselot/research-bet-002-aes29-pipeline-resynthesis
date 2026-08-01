#!/usr/bin/env python3
"""Randomized XOR common-subexpression search for the AES29 final affine map.

This deliberately freezes the released circuit through its final AND gate and
resynthesizes only the eight output masks from the normalized XAG certificate.
"""
from __future__ import annotations

import argparse
import heapq
import random
import re
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
UPSTREAM = ROOT / "upstream"
XAG = UPSTREAM / "certificates" / "aes29.xag"
BASE = UPSTREAM / "circuits" / "aes-sbox-fwd-g228-a29-d35-ad6.slp"


def parse_xag():
    and_rows = []
    outputs = []
    for raw in XAG.read_text().splitlines():
        p = raw.split()
        if p[:1] == ["AND"]:
            and_rows.append((p[1], int(p[2], 16), int(p[3], 16)))
        elif p[:1] == ["OUTPUT"]:
            outputs.append((p[1], int(p[2], 16)))
    assert len(and_rows) == 29 and len(outputs) == 8
    return and_rows, outputs


def trial(output_masks, seed, slack=0):
    rng = random.Random(seed)
    # Bit zero is the affine constant; synthesize homogeneous parts first.
    exprs = [set(i for i in range(1, 38) if (m >> i) & 1) for _, m in output_masks]
    definitions = []
    next_signal = 38
    while True:
        freq = Counter()
        for e in exprs:
            q = sorted(e)
            for i, a in enumerate(q):
                for b in q[i + 1 :]:
                    freq[(a, b)] += 1
        if not freq:
            break
        top = max(freq.values())
        # A shared pair costs one XOR and saves one XOR in every occurrence;
        # require at least two occurrences for a strict net saving.
        if top < 2:
            break
        floor = max(2, top - slack)
        choices = [pair for pair, n in freq.items() if n >= floor]
        # Bias toward the immediate gain without making it compulsory. This
        # lets the search escape greedy choices that block later sharing.
        if slack == 0:
            a, b = rng.choice(choices)
        else:
            weights = [1 << (freq[pair] - floor) for pair in choices]
            a, b = rng.choices(choices, weights=weights, k=1)[0]
        y = next_signal
        next_signal += 1
        definitions.append((y, a, b))
        for e in exprs:
            if a in e and b in e:
                e.remove(a)
                e.remove(b)
                e.add(y)
    cost = len(definitions) + sum(max(0, len(e) - 1) for e in exprs)
    return cost, definitions, exprs


def prefix_and_atom_wires():
    lines = BASE.read_text().splitlines()
    inside = False
    prefix = []
    atoms = []
    depths = {f"U{i}": 0 for i in range(8)}
    for raw in lines:
        s = raw.split("#", 1)[0].strip()
        if s == "begin SLP":
            inside = True
            continue
        if not inside:
            continue
        if s == "end SLP":
            break
        p = s.split()
        prefix.append(s)
        depths[p[1]] = 1 + max(depths[x] for x in p[2:])
        if p[0] == "AND":
            atoms.append(p[1])
        if len(atoms) == 29:
            break
    assert len(atoms) == 29
    return prefix, atoms, depths


def emit(path, seed, result, output_masks, balanced=False):
    cost, definitions, exprs = result
    prefix, atoms, wire_depth = prefix_and_atom_wires()
    signal = {i + 1: f"U{i}" for i in range(8)}
    signal.update({9 + i: w for i, w in enumerate(atoms)})
    signal_depth = {i: wire_depth[w] for i, w in signal.items()}
    used_names = {p.split()[1] for p in prefix}
    next_tmp = 1 + max(int(x[1:]) for x in used_names if re.fullmatch(r"t\d+", x))
    body = list(prefix)
    for y, a, b in definitions:
        out = f"t{next_tmp}"
        next_tmp += 1
        body.append(f"XOR {out} {signal[a]} {signal[b]}")
        signal[y] = out
        signal_depth[y] = 1 + max(signal_depth[a], signal_depth[b])
    for ((out_name, mask), e) in zip(output_masks, exprs):
        terms = list(e)
        assert terms
        if balanced and len(terms) > 1:
            heap = [(signal_depth[t], t) for t in terms]
            heapq.heapify(heap)
            while len(heap) > 1:
                da, a = heapq.heappop(heap)
                db, b = heapq.heappop(heap)
                last = not heap
                dest = out_name if last and not (mask & 1) else f"t{next_tmp}"
                if dest.startswith("t"):
                    next_tmp += 1
                body.append(f"XOR {dest} {signal[a]} {signal[b]}")
                y = max(signal) + 1
                signal[y] = dest
                signal_depth[y] = 1 + max(da, db)
                heapq.heappush(heap, (signal_depth[y], y))
            cur = signal[heap[0][1]]
        else:
            cur = signal[terms[0]]
        for j, term in enumerate(terms[1:] if not balanced else []):
            last = j == len(terms) - 2
            # If an affine constant is required, reserve the output name for NOT.
            dest = out_name if last and not (mask & 1) else f"t{next_tmp}"
            if dest.startswith("t"):
                next_tmp += 1
            body.append(f"XOR {dest} {cur} {signal[term]}")
            cur = dest
        if mask & 1:
            body.append(f"NOT {out_name} {cur}")
        elif len(terms) == 1:
            # The container grammar has no wire aliases. This case is included
            # for completeness and is charged as an extra XOR.
            z = f"t{next_tmp}"
            next_tmp += 1
            body.append(f"XOR {z} U0 U0")
            body.append(f"XOR {out_name} {cur} {z}")
    counts = Counter(s.split()[0] for s in body)
    max_tmp = max(int(s.split()[1][1:]) for s in body if re.fullmatch(r"t\d+", s.split()[1]))
    header = (
        f"# AES29 final-affine randomized CSE candidate, seed {seed}.\n"
        f"# Tally: {sum(counts.values())} gates, {counts['AND']} AND, "
        f"{counts['XOR']} XOR, {counts['NOT']} NOT\n\n"
        "begin circuit AES-SBOX-FWD-A29-OUTPUT-CSE\n"
        "Inputs: U0:U7\nOutputs: S0:S7\n"
        f"Internal: t1:t{max_tmp}\n"
        "GateSyntax: GateName Output Inputs\nbegin SLP\n"
    )
    path.write_text(header + "\n".join(body) + "\nend SLP\nend circuit\n")
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=29000000)
    ap.add_argument("--slack", type=int, default=0)
    ap.add_argument("--balanced", action="store_true")
    ap.add_argument("--out", type=Path, default=ROOT / "candidate_output_cse.slp")
    args = ap.parse_args()
    _, outputs = parse_xag()
    best = None
    best_seed = None
    for seed in range(args.seed, args.seed + args.trials):
        got = trial(outputs, seed, args.slack)
        if best is None or got[0] < best[0]:
            best, best_seed = got, seed
            print("best", got[0], "output XOR", "seed", seed, flush=True)
    counts = emit(args.out, best_seed, best, outputs, args.balanced)
    print("wrote", args.out, dict(counts), "seed", best_seed)


if __name__ == "__main__":
    main()
