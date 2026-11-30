# CONTEXT — background for the coding agent

You are helping Kabir Minhas (UVA CS undergrad, BS/MS track) build a **solo final project** for CS 6501 *Economics of Distributed Systems* (Prof. Matheus V. X. Ferreira, Fall 2026). Read this file, then `SPEC.md`. When this file and SPEC.md disagree, SPEC.md wins.

Kabir wants the project **simple and explainable**: he must be able to present and defend every part without AI help (course Gen-AI policy). Prefer clear, commented code over clever code. Do not add features beyond the current phase.

---

## 1. One-paragraph summary

The Deferred Revelation Auction (DRA) makes a second-price auction credible: bidders commit to sealed bids with a deposit, then reveal; anyone who doesn't reveal loses the deposit, which makes the auctioneer's fake (shill) bids unprofitable. The DRA treats every missing reveal as a *choice*. In a real network, honest bidders crash or reveal late, and that looks identical to a hiding shill, so honest bidders get punished too. The deposit must be **large enough to deter shills** but **small enough that honest bidders still join**. We simulate this and map the safe range of deposits as the failure rate p grows.

## 2. Vocabulary

| Term | Meaning |
|---|---|
| Value v | What the item is worth to a bidder; private |
| Bid | Submitted number; honest bidders bid v (DRA is strategyproof) |
| b1, b2 | Highest / second-highest **revealed real** bids |
| Reserve r | Seller's minimum price; no bid ≥ r ⇒ no sale |
| Revenue | What the winner pays (not "price minus reserve") |
| Shill bid s | Fake bid by the auctioneer under a fake identity; commits + posts a deposit like everyone |
| Deposit / collateral C | Same amount for every committer; returned on reveal, **burned** on non-reveal |
| C* | Smallest deposit that makes every shill bid unprofitable |
| p | Probability an honest reveal fails |
| T, λ | Reveal deadline; delays ~ Exp(λ) so p = e^(−λT) |
| ρ | Cost per unit time of having the deposit locked |
| u(v) | Expected auction surplus of a revealed bidder with value v (win prob × margin) — the *gain* side |
| p·C | Expected deposit loss — the *cost* side |
| Cutoff v̂ | Bidders with v ≥ v̂ join; found by fixed-point iteration |

## 3. Background chain (why the project exists)

1. **Second-price auction** (Vickrey 1961): winner pays the 2nd-highest bid; bidding your true value is optimal regardless of others (strategyproof) because your bid decides *whether* you win, not *what* you pay.
2. **Reserve** (Myerson 1981): second-price + optimal reserve maximizes expected revenue for regular distributions. U[0,1] ⇒ r = 0.5; n = 2 revenue rises from 1/3 to 5/12.
3. **Credibility** (Akbarpour & Li 2020): an auction is credible if the auctioneer can't profit from deviations no bidder can detect. Trilemma — at most two of {static, strategyproof, credible}: first-price = static + credible; second-price = static + strategyproof (shills break it); ascending = strategyproof + credible but unbounded rounds.
4. **Shill attack on sealed second-price:** auctioneer sees bids, adds a fake bid just under the top bid, winner pays more; undetectable.
5. **DRA** (Ferreira & Weinberg 2020): commit (hiding + binding commitments + deposit) → reveal → second-price with reserve; non-revealers forfeit deposit. The shill must be committed before seeing bids, and afterwards the only choice is reveal/hide:

| Shill lands | Auctioneer does | Effect |
|---|---|---|
| above b1 | hide (revealing = shill wins, no sale) | loses C (or reveals and gets 0 if C > price) |
| between b2 and b1 | reveal | winner pays s instead of b2 → gain s − b2 |
| below b2 / below r | reveal | no effect |

   With a large enough deposit, expected overshoot losses exceed sweet-spot gains ⇒ credible + strategyproof + optimal in two rounds. Valid for MHR / α-strongly-regular values (uniform qualifies); may fail for non-MHR (Essaidi, Ferreira & Weinberg 2022).
6. **Gap we study:** crash vs slow vs strategic non-reveal are indistinguishable in asynchronous networks (FLP 1985; failure detectors, Chandra & Toueg 1996). Rational + faulty participants together: BAR fault tolerance (Aiyer et al. 2005).

## 4. Key mechanics to get right

- **Two opposite effects of p on C\*:** (a) fewer revealed real bids ⇒ wider b1–b2 gap ⇒ bigger shill sweet spot ⇒ C* up; (b) if the top honest bidder fails, a sweet-spot shill becomes the top bid and must be hidden ⇒ more shill losses ⇒ C* down. The simulation decides which wins. Do not hard-code a direction.
- **Low-value bidders drop out first:** p·C is a fixed dollar cost for everyone, but u(v) is tiny for low v.
- **Participation is a fixed point:** u(v) depends on how many rivals join.
- **Deposit beyond the price adds nothing:** in the overshoot case the auctioneer can reveal and accept no sale, so its loss is min(C, price).
- **Burned, never paid to the auctioneer.** If paid to the auctioneer: hiding a shill is free and censoring low bidders is pure profit ⇒ not credible (Phase 2 result).

## 5. Decision log (with reasons — do not change without asking Kabir)

| Decision | Reason |
|---|---|
| Forfeited deposits are burned | Required for credibility when the auctioneer could profit from non-reveals; simplest |
| Values U[0,1], i.i.d. | Standard, MHR (DRA guarantee applies), closed-form checks exist |
| Reserve fixed at 0.5 | Myerson-optimal for U[0,1]; re-optimizing as bidders drop out is out of scope (mention as limitation) |
| One shill, never fails | Matches the DRA threat model; auctioneer controls its own reveal |
| p constant, independent of value | Baseline; value-dependent p (high-value bidders buy reliability) = paper discussion only |
| Interim participation (decide after seeing v) | Realistic; produces a value cutoff |
| Bidders assume no shill when deterred | A rational auctioneer doesn't shill when C ≥ C* |
| Participation criterion = revenue ≥ 90% of p = 0 benchmark | Concrete, seller-relevant; cutoff criterion kept behind a flag (open decision) |
| Exponential delays, λ = 1 | Gives p(T) = e^(−λT) and closed-form T* = ln(λ/ρ)/λ |
| Phase 1 mandatory; Phases 2, 3 optional; large-n sweep gated on pilot timing | Solo, ~6 days to presentation |
| NumPy + Numba + joblib; SimPy only for Phase 2 | Monte Carlo is embarrassingly parallel; DES not needed when p(T) is a formula |

## 6. Teacher feedback being addressed

Prof. Ferreira asked for deeper analysis/extensions:
- p hard to estimate / changes over time → Phase 3 robust window. Note: observed non-reveal rate = honest failures + hidden shills; the auctioneer knows its own shills (so knows p) but has incentive to misreport; bidders can estimate their own failure rate (noisy). Adaptive learning = future work.
- "Why not a very long deadline?" → Phase 1 deadline tradeoff: locked-deposit cost ρCT gives interior optimum T*; long T is useless for perishable goods (blockspace, GPU slots, real-time ads) and when delays are heavy-tailed/adversarial; fine for non-perishable items (domain names, NFTs, spectrum).
- Auctioneer influencing delays → Phase 2 censorship analysis.

## 7. References (verify titles/venues before citing)

- Ferreira, M. V. X. & Weinberg, S. M. (2020). Credible, Truthful, and Two-Round (Optimal) Auctions via Cryptographic Commitments. ACM EC. https://arxiv.org/abs/2004.01598
- Akbarpour, M. & Li, S. (2020). Credible Auctions: A Trilemma. Econometrica 88(2).
- Essaidi, M., Ferreira, M. V. X. & Weinberg, S. M. (2022). Credible, Strategyproof, Optimal, and Bounded Expected-Round Single-Item Auctions for all Distributions. https://arxiv.org/abs/2205.14758
- Chitra, T., Ferreira, M. V. X. & Kulkarni, K. (2024). Credible, Optimal Auctions via Public Broadcast. AFT 2024 (LIPIcs). — key for Phase 2; check overlap.
- Ganesh, A. & Zhang, Q. (2025). Truthful, Credible, and Optimal Auctions for Matroids via Blockchains and Commitments. https://arxiv.org/abs/2507.04592 — collateral lower bound (largest monopoly reserve).
- Vickrey, W. (1961). Counterspeculation, Auctions, and Competitive Sealed Tenders. Journal of Finance.
- Myerson, R. (1981). Optimal Auction Design. Mathematics of Operations Research.
- Fischer, M., Lynch, N. & Paterson, M. (1985). Impossibility of Distributed Consensus with One Faulty Process. JACM.
- Chandra, T. & Toueg, S. (1996). Unreliable Failure Detectors for Reliable Distributed Systems. JACM.
- Aiyer, A. et al. (2005). BAR Fault Tolerance for Cooperative Services. SOSP.

## 8. Working rules for the agent

- Follow SPEC.md phase order; stop at the §6 timing gate and report before large-n runs.
- Make every acceptance check in SPEC §7 pass before generating figures.
- Keep results reproducible (fixed seed, common random numbers, Parquet outputs, figures only from Parquet).
- Comment each module with the plain-English rule it implements (Kabir must explain it in his presentation).
- Log any modeling ambiguity as a question for Kabir instead of silently choosing.
- The final paper must disclose LLM use (Claude for brainstorming, background explanations, slides, proposal drafting, and coding help).
