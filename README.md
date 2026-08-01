# Research Bet #002: Pipeline Resynthesis of a 29-AND AES S-box

This repository releases two verified forward AES S-box circuits on the
fixed 29-AND nonlinear graph:

| Circuit | AND | XOR | NOT | Depth | AND-depth |
|---|---:|---:|---:|---:|---:|
| headline | 29 | **158** | 4 | 30 | 6 |
| depth trade-off | 29 | 159 | 4 | **29** | 6 |

The headline circuit improves Research Bet #001 by another three XOR gates
and one depth level. Relative to the public 29-AND implementation, it saves 37
XOR gates and five ordinary-depth levels without changing any nonlinear
factor.

## Verify

```sh
python3 verify_all.py
python3 verify_all.py circuits/aes-sbox-fwd-g192-a29-x159-n4-d29-ad6.slp
```

The verifier uses only the Python standard library. It checks fixed SHA-256
digests, syntax and dependencies, exact gate counts and depths, all 256 AES
inputs, and identity of the complete normalized 29-AND graph.

## Reproduce the winning seed

```sh
python3 scripts/fetch_upstream.py
python3 scripts/pipeline_search.py \
  --seed 30219589 --trials 1 --max-output-xor 66 \
  --out circuits/reproduced-x158-d30.slp \
  --ledger evidence/reproduced-local.json
python3 verify_all.py circuits/reproduced-x158-d30.slp
```

The pipeline first resynthesizes the eight output masks jointly. It then
rewires every affine operation to an equivalent earlier expression of minimum
depth, searches exact-mask substitutions that expose dead affine gates,
eliminates those gates while retaining all 29 AND gates, and repeats depth
rewiring to a fixed point. See [METHOD.md](METHOD.md).

## Frozen provenance

- headline seed: `30219589`
- headline SHA-256: `c2d31516176f4bef5c224ebf2c3f9a6ca61dbce921632ce597ca12a5be4abf8f`
- depth-trade-off seed: `30220438`
- depth-trade-off SHA-256: `1ef6f80648babe70dca749db0e02846a60b14edf1ea9fd07afc3754b4e0168e5`
- discovery timestamp: `2026-07-31T18:44:59+02:00`
- freeze timestamp: `2026-08-01T13:01:16Z`
- upstream commit: `8f722b52bc5b0f30f51211457f2b0d03af1b35b8`

The canonical machine-readable record is [FREEZE.json](FREEZE.json). All
release-file hashes are listed in `MANIFEST.sha256`.

## Public positioning

The scientific result is the circuit and the new exact-mask pipeline method.
Workflow timing, paid-compute cost, and the solo AI-guided process are
secondary methodological observations.

