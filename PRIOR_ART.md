# Dated prior-art screen

Initial screen performed: **31 July 2026**. Targeted update performed:
**1 August 2026**, after the 29-AND/158-XOR/depth-30 candidate had passed
automatic verification.

## Result of the screen

No public circuit matching or dominating either new Pareto point at 29 AND was
found.
The only located public 29-AND AES forward S-box construction is the 12 July
2026 release by umizame and GPT-5.6 Pro. Its concrete implementation has 29
AND, 195 XOR, 4 NOT, ordinary depth 35, and AND-depth 6.

The headline circuit has 29 AND, 158 XOR, 4 NOT, ordinary depth 30, and
AND-depth 6. The companion has 29 AND, 159 XOR, 4 NOT, ordinary depth 29, and
AND-depth 6. Both improve affine gate count and ordinary depth without
changing the nonlinear graph.

## Sources and searches

The screen covered:

- the public 29-AND article and source repository;
- the NIST Circuit Complexity list and `usnistgov/Circuits` corpus;
- Yale's circuit-minimization collection and older AES multiplicative-
  complexity papers referenced by the public construction;
- exact and descriptive web searches for combinations of `AES S-box`,
  `29 AND`, `158 XOR`, `159 XOR`, `depth 29`, `depth 30`, exact-mask rewiring,
  and affine resynthesis;
- GitHub code search for `AES29-XAG`, the normalized certificate masks, the
  published filename, and the candidate metrics;
- all public branches, tags, issues, and pull requests of the upstream source
  repository.

GitHub code search located `AES29-XAG` only in the upstream repository. The
upstream repository had one public branch at commit
`8f722b52bc5b0f30f51211457f2b0d03af1b35b8`, no tags, no issues, and no pull
requests. No 29-AND/158-XOR or 29-AND/159-XOR artifact was found.
Authenticated GitHub code search also returned no result for the exact
headline digest, the canonical release filename, or the metric phrase
`29 AND, 158 XOR`.

Primary URLs:

- <https://umizame.github.io/S-box_29-AND/>
- <https://github.com/umizame/S-box_29-AND>
- <https://csrc.nist.gov/Projects/circuit-complexity/list-of-circuits>
- <https://github.com/usnistgov/Circuits>
- <https://www.cs.yale.edu/homes/peralta/CircuitStuff/CMT.html>

## Limitation

This search supports the claim that the released implementation was previously
unpublished in publicly accessible and indexed sources on the screening date.
It cannot prove the absence of an inaccessible, private, unindexed, or
independently obtained circuit. Any archival paper should repeat the search in
scholarly databases and invite corrections from specialists.
