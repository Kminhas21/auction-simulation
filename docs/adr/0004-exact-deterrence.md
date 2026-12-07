# Compute the shill's profit exactly instead of testing it statistically

Deterrence decided the safe window, and it was a Monte Carlo yes/no answer. Noise broke it repeatedly (ADR-0003): a near-reserve shill passed 2 s.e. by luck, the 3 s.e. fix biased the floor C* one to two grid steps low, and at n >= 20 the shill's loss was so rare that samples without it looked profitable with a tiny s.e. (n = 20 failed on 4 of 12 seeds). The burn-rule shill profit has a closed form: describe each bidder by their revealed bid, whose CDF G(x) = 1 - (1 - p)(1 - max(x, v-hat)) is piecewise linear, and the top two bids follow ordinary order statistics. So Phase 1 now computes profit and revenue exactly and calls a cell deterred when no shill bid earns more than 1e-12.

## Considered options

- **More trials or importance sampling.** Rejected: still a statistical test with a threshold to argue about, and slower.
- **Exact formulas for every phase.** Rejected for now: censorship under the other forfeit rules (Phase 2) adds k*C terms over subsets; its effects are large (+2.2 / +2.5) and far from the noise, so Monte Carlo stays there.

## Consequences

- No seed, no standard error and no grid-step bias in Phase 1; C* = 0.5 exactly at n = 1, and large n is as trustworthy as small n.
- The Monte Carlo engine stays for Phase 2 and as an independent check: the tests require exact and Monte Carlo to agree within 4 s.e. on 27 cells.
- Phase 1 is much faster, which makes root-found curves (#11) cheap.
