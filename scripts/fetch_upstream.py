#!/usr/bin/env python3
"""Fetch the exact public AES29 source commit used by the campaign."""
from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DST = ROOT / "scripts" / "upstream"
COMMIT = "8f722b52bc5b0f30f51211457f2b0d03af1b35b8"
FILES = {
    "circuits/aes-sbox-fwd-g228-a29-d35-ad6.slp": "f41861c4b15bc78840708a5da2fab6ca9dd204c1e3e572cae49912c713bf18d3",
    "certificates/aes29.xag": "862446d12293b21bfafbd7e958502301619a596e6bf3cb7a3b22f3f830926264",
}

if not DST.exists():
    subprocess.run(
        ["git", "clone", "--no-checkout", "https://github.com/umizame/S-box_29-AND.git", str(DST)],
        check=True,
    )
subprocess.run(["git", "-C", str(DST), "fetch", "origin", COMMIT], check=True)
subprocess.run(["git", "-C", str(DST), "checkout", "--detach", COMMIT], check=True)
for relative, expected in FILES.items():
    got = hashlib.sha256((DST / relative).read_bytes()).hexdigest()
    if got != expected:
        raise SystemExit(f"digest mismatch for {relative}: {got}")
print(f"PASS: pinned upstream {COMMIT}; {len(FILES)} artifact digests")

