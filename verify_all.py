#!/usr/bin/env python3
"""Standalone exhaustive verifier for the Research Bet 002 AES29 circuits."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import hashlib
import re
import sys

ROOT = Path(__file__).resolve().parent
DEFAULT = ROOT / "circuits" / "aes-sbox-fwd-g191-a29-x158-n4-d30-ad6.slp"
EXPECTED = {
    "c2d31516176f4bef5c224ebf2c3f9a6ca61dbce921632ce597ca12a5be4abf8f": {
        "name": "headline 158-XOR/depth-30 circuit",
        "counts": Counter({"XOR": 158, "AND": 29, "NOT": 4}),
        "depth": 30,
    },
    "1ef6f80648babe70dca749db0e02846a60b14edf1ea9fd07afc3754b4e0168e5": {
        "name": "159-XOR/depth-29 Pareto companion",
        "counts": Counter({"XOR": 159, "AND": 29, "NOT": 4}),
        "depth": 29,
    },
}
EXPECTED_ANDS = (
    (0x1E4,0x10E),(0x10C,0x18C),(0xE8,0x82),(0x1B2,0x1CE),(0xB2,0xD2),
    (0x100,0x11C),(0x56,0xC0),(0x1BE,0x15E),(0x1E8,0x19E),(0x1ECF6,0x1D06A),
    (0x2B60A,0x730EA),(0x75AFC,0x2E080),(0x330EA,0x140000),(0xB5AFC,0x2730EA),
    (0x42B7EC,0xB5A94),(0x42B76E,0xB5B9A),(0x49ED92,0xB5AFE),(0x42B662,0xB5B72),
    (0x49EC9E,0xB5B1A),(0x21D0A4,0x32E1E0),(0x21D1B8,0x32E02E),(0x133138,0x32E1FC),
    (0x21D10A,0x32E12E),(0x13318A,0x32E04E),(0x636748,0x39BB74),(0x6366D6,0x39BBB4),
    (0x5ADCAA,0x39BB02),(0x636768,0x39BA5C),(0x5ADD14,0x39BB54),
)
EXPECTED_OUTPUTS = (0x2491BA35CE,0x257BBA3B95,0x2E6532EE01,0x19DBBA4B98,
                    0x189EBA357C,0xC0332E152,0xDB00B2BF9,0x19B508A44B)


def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit(f"FAIL: {message}")


def parse(path: Path):
    operations = []
    inside = False
    defined = {f"U{i}" for i in range(8)}
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if line == "begin SLP":
            inside = True
            continue
        if line == "end SLP":
            inside = False
            continue
        if not inside or not line:
            continue
        p = line.split()
        require((len(p) == 4 and p[0] in {"XOR", "AND"}) or
                (len(p) == 3 and p[0] == "NOT"), f"syntax at line {lineno}")
        op, out, a = p[:3]
        b = p[3] if len(p) == 4 else None
        require(out not in defined, f"wire redefinition at line {lineno}")
        require(a in defined and (b is None or b in defined), f"dependency at line {lineno}")
        require(re.fullmatch(r"t[1-9][0-9]*|S[0-7]", out) is not None,
                f"undeclared wire at line {lineno}")
        defined.add(out)
        operations.append((op, out, a, b))
    require(all(f"S{i}" in defined for i in range(8)), "missing output")
    return operations


def gf_mul(a: int, b: int) -> int:
    result = 0
    for _ in range(8):
        if b & 1:
            result ^= a
        a = ((a << 1) & 0xFF) ^ (0x1B if a & 0x80 else 0)
        b >>= 1
    return result


def aes_sbox(x: int) -> int:
    inverse = 0
    if x:
        inverse, base, exponent = 1, x, 254
        while exponent:
            if exponent & 1:
                inverse = gf_mul(inverse, base)
            base = gf_mul(base, base)
            exponent >>= 1
    out = 0
    for i in range(8):
        bit = ((inverse >> i) ^ (inverse >> ((i+4)&7)) ^ (inverse >> ((i+5)&7)) ^
               (inverse >> ((i+6)&7)) ^ (inverse >> ((i+7)&7)) ^ (0x63 >> i)) & 1
        out |= bit << i
    return out


def evaluate(ops, x: int) -> int:
    wire = {f"U{i}": (x >> (7-i)) & 1 for i in range(8)}
    for op, out, a, b in ops:
        if op == "XOR": wire[out] = wire[a] ^ wire[b]
        elif op == "AND": wire[out] = wire[a] & wire[b]
        else: wire[out] = wire[a] ^ 1
    return sum(wire[f"S{i}"] << (7-i) for i in range(8))


def metrics(ops):
    depth = {f"U{i}": 0 for i in range(8)}
    ad = dict(depth)
    counts = Counter()
    for op, out, a, b in ops:
        args = (a,) if b is None else (a,b)
        counts[op] += 1
        depth[out] = 1 + max(depth[v] for v in args)
        ad[out] = max(ad[v] for v in args) + (op == "AND")
    return counts, max(depth[f"S{i}"] for i in range(8)), max(ad[f"S{i}"] for i in range(8))


def normalize(ops):
    masks = {f"U{i}": 1 << (i+1) for i in range(8)}
    ands = []
    for op, out, a, b in ops:
        if op == "XOR": masks[out] = masks[a] ^ masks[b]
        elif op == "NOT": masks[out] = masks[a] ^ 1
        else:
            ands.append((masks[a], masks[b]))
            masks[out] = 1 << (8 + len(ands))
    return tuple(ands), tuple(masks[f"S{i}"] for i in range(8))


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else DEFAULT
    require(len(sys.argv) <= 2, "usage: python3 verify_all.py [circuit.slp]")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    expected = EXPECTED.get(digest)
    require(expected is not None, f"unrecognized release digest {digest}")
    ops = parse(path)
    counts, depth, and_depth = metrics(ops)
    require(counts == expected["counts"], f"counts {counts}")
    require((depth, and_depth) == (expected["depth"], 6), f"depths {(depth, and_depth)}")
    require(normalize(ops) == (EXPECTED_ANDS, EXPECTED_OUTPUTS), "published XAG identity")
    for x in range(256):
        require(evaluate(ops, x) == aes_sbox(x), f"AES mismatch at {x:02x}")
    print(f"PASS: AES forward S-box; 29 AND, {counts['XOR']} XOR, 4 NOT; depth {depth}; "
          f"AND-depth 6; all 256 inputs; published XAG identity; sha256 {digest}")


if __name__ == "__main__":
    main()
