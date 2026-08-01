# Exact-mask pipeline resynthesis

## Starting point

Research Bet #001 retained the public construction's complete 29-AND
nonlinear graph and jointly resynthesized only the eight final affine outputs.
That produced a 29-AND, 161-XOR, 4-NOT circuit of ordinary depth 31.

The limitation was structural: choosing a good output network can leave
equivalent affine expressions duplicated elsewhere, including before and
between AND gates. A final-output optimizer cannot reclaim those gates.

## Representation

Every affine wire is represented by an exact bit mask over the affine
constant, the eight input variables, and the preceding nonlinear atoms. The
mask is a semantic identity certificate inside the normalized XAG. Two wires
with the same mask are interchangeable wherever both are causally available.

Every AND gate retains its position in the nonlinear schedule and its two
ordered factor masks. The search is therefore free to change affine
realization while unable to change the 29-AND construction accidentally.

## Four-stage operator

1. **Joint output CSE.** A seeded randomized search extracts XOR pairs shared
   by the eight output masks. Only networks reaching the observed 66-XOR
   output-layer minimum enter the portfolio.
2. **Depth rewiring.** For every affine operation, the algorithm enumerates
   earlier exact-mask realizations and substitutes the shallowest causally
   available pair. AND operands may be replaced only by earlier wires with the
   identical factor mask.
3. **Dead-code-exposing resubstitution.** The optimizer tries alternative
   exact-mask XOR or NOT decompositions. A proposal is accepted only when
   backward liveness removes at least one gate and all 29 AND gates remain.
4. **Fixed-point depth repair.** Depth rewiring runs again because a count
   rewrite can expose a better depth realization. Dead affine operations are
   removed once more.

This is a joint resynthesis of adjacent affine regions around a fixed
nonlinear skeleton. It is stronger than output-only common-subexpression
elimination and safer than unrestricted graph mutation because normalized-XAG
identity is an invariant of every accepted move.

## Empirical selection

The first 20,000-seed batch contained 104 output networks at the observed
66-XOR minimum. After the pipeline, the XOR histogram was 72 candidates at
160, 30 at 159, and 2 at 158. Seed `30219589` gave the headline point
158 XOR/depth 30. A separate seed, `30220438`, gave the nondominated
159 XOR/depth 29 point.

A second independent 20,000-seed batch found another 158-XOR/depth-30
candidate. A broadened transformation of all 740 networks costing at most 67
output XORs did not improve the frontier. These negative runs are retained in
the evidence ledger.

## Why the gain appeared

The output-only search found low-cost affine networks but optimized size and
depth in one region. Exact-mask rewiring created causal substitutions across
region boundaries. One such substitution made an affine gate globally dead;
removing it reduced 159 XOR to 158 without touching the AND graph. The final
depth pass recovered a depth-30 realization after that deletion.

The productive search unit was therefore not an individual XOR identity. It
was a composed operator: generate diverse low-cost output networks, normalize
their semantics, expose cross-region equivalences, accept only verified
dead-code gains, and repair depth.

## Verification boundary

Search-time invariants reject malformed or noncausal candidates. The release
verifier independently checks both retained points using fixed digests, exact
metrics, complete evaluation of the 256-input AES truth table, and equality of
all normalized AND factors and output masks. No metric or correctness claim
depends on model judgment.

