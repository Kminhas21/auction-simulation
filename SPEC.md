# SPEC — Crashed or Cheating? Deposit Sizing in Commit-Reveal Auctions

Owner: Kabir Minhas (solo) · CS 6501 Economics of Distributed Systems, UVA, Fall 2026
Deadlines: project presentation **Fri 12/04**, final paper **Fri 12/11** (≤ 10 pages + appendix)
Read `CONTEXT.md` first for background, vocabulary, and why each decision below was made.

---

## 1. Goal

Simulate the Deferred Revelation Auction (DRA) when **honest bidders' reveals can fail** (crash / late message) and find the range of deposits **C** that both

1. **deter shills** — the auctioneer's fake bid is unprofitable, and
2. **keep participation** — honest bidders still find joining worthwhile,

as a function of the failure probability **p**. Show the window shrinks as p grows and closes at **p_max**.

Phases 1–3 are committed scope (in that order). The bidder-count sweep is pre-approved if the §6 pilot estimates < 30 min total.

---

## 2. Model (Phase 1)

### 2.1 Primitives

| Symbol | Meaning | Default |
|---|---|---|
| n | potential honest bidders | pilot: 2, 3, 5 (see §6 gate) |
| v_i | private values, i.i.d. Uniform[0, 1] | — |
| r | reserve price (fixed, not re-optimized) | 0.5 (Myerson-optimal for U[0,1]) |
| C | deposit, same for every committer incl. the shill | sweep 0 → 1.0 |
| p | P(an honest reveal fails), independent of value and of other bidders | sweep 0 → 0.5 |
| T, λ | reveal deadline; delay ~ Exp(λ), so p(T) = e^(−λT) | λ = 1 |
| ρ | per-unit-time cost of locked deposit | 0.01 (sweep 0.001–0.1) |
| seed | RNG seed; use **common random numbers** across all grid cells | 2026 |

Units: values, prices, and deposits share one unit (fraction of max value).

### 2.2 Timeline of one auction

1. **Participation.** Each honest bidder, knowing v_i, joins iff
   `(1 − p) · u(v_i) ≥ p · C` (Phase 1 baseline; the deadline variant in §4.2 adds `+ ρ·C·T` to the right side).
   u(v) = expected auction surplus of a *revealed* bidder with value v given who else joins (§2.4).
2. **Commit.** Joiners commit to bid = v_i (truthful) and post C. The auctioneer may commit one shill bid s ∈ [0, 1] (posting C), **before seeing any real bid**. All commitments sit on a **public bulletin board** (as in Chitra, Ferreira & Kulkarni 2024), so every bidder sees the same commitments and the auctioneer cannot tailor fakes per bidder (the stronger attacker of Ferreira & Weinberg 2020 §4 is out of scope).
3. **Reveal.** Each honest joiner's reveal fails independently w.p. p → deposit **burned**, bid excluded. The shill never fails (the auctioneer controls its own message).
4. **Shill decision.** After seeing all revealed real bids, the auctioneer reveals or conceals the shill, whichever pays more (§2.3). When choosing s it knows n, p, and the bidders' cutoff v̂, but not their values (strongest blind attacker).
5. **Outcome.** Among revealed bids (real + shill if revealed): highest bid ≥ r wins and pays max(second-highest revealed bid, r). If the highest revealed bid is the shill → **no sale, revenue 0**. Unrevealed deposits are burned (never paid to the auctioneer in Phase 1).

### 2.3 Shill decision rule (per auction)

Let b1 ≥ b2 be the top two revealed **real** bids (missing → −∞), price0 = max(b2, r) if b1 ≥ r else no sale.

| Case | Auctioneer payoff (revenue − own burned deposit) |
|---|---|
| no shill | price0 (0 if no sale) |
| s ≤ b1 and s ≥ max(b2, r) — sweet spot (a tie goes to the real bidder, as in Ferreira & Weinberg Ex. 4.1) | reveal → winner pays s; payoff s |
| s < max(b2, r) or s < r | reveal → no effect; payoff price0 |
| s > b1, b1 ≥ r | best of: hide → price0 − C; reveal → 0 (no sale, deposit returned). Payoff = max(price0 − C, 0) |
| no real bid ≥ r | reveal (nothing to lose); payoff 0 |

Shill profit at (s, C) = E[payoff with shill at s] − E[payoff with no shill].
Note: the loss in the overshoot case is min(C, price0) — a deposit larger than the price adds no extra deterrence. Report this in the paper.

### 2.4 Participation equilibrium (fixed point)

u(v) depends on how many rivals join, which depends on everyone's u(v). Solve for a symmetric cutoff v̂ (join iff v ≥ v̂; always v̂ ≥ r):

1. u(v; c) in closed form via the payoff identity (utility = integral of win probability), when rivals join iff value ≥ c:
   u(v; c) = ∫_r^v G(x)^(n−1) dx, where G(x) = 1 − (1 − p)(1 − max(x, c)) is the chance one rival does not show a revealed bid above x.
   A Monte Carlo estimate of u(v) is kept as a test only (§7).
2. Equilibrium: the bidder exactly at the cutoff breaks even when every rival uses the same cutoff: (1 − p)·u(v̂; v̂) = p·C. The left side rises in v̂, so there is one root (SciPy `brentq` on [r, 1]); if even v̂ = 1 cannot break even, nobody joins (v̂ = 1).
3. Why not iterate "guess v̂, re-solve": it oscillates (fewer rivals raises u, pushing the next guess back down) and failed to converge in ~half the grid cells when tried.

**Shill assumption inside participation:** participation is always computed assuming **no shill**; deterrence (§2.5) is then checked against that participation. Self-consistent: if the cell is deterred, no shill is the right belief; if not, the cell is outside the safe window anyway. (Only F4's revenue numbers in undeterred cells are "what-if bidders trusted" values — label them so.)

### 2.5 Deterrence threshold C*(p)

For a fixed participation profile, C* = smallest C such that max_s profit(s, C) ≤ 0, over an s-grid (step 0.005). Because participation depends on C, evaluate **per grid cell (p, C)**:

- `deterred(p, C)` = [for every s, profit(s, C | participation at (p, C)) ≤ 3 s.e.] — no shill earns a profit statistically above zero. A strict "≤ 0" never deters in simulation: at C ≥ 0.5 the true best profit sits just below 0 (≈ −3e-5) while noise is ≈ 1e-4. The bar is 3 s.e., not 2, because ~200 shill bids are tested per cell: at 2 s.e. a shill tied with the reserve (s = 0.505, true profit ≈ 0) passed by luck in the final run and cut ex-ante n = 3 p_max from 0.13 to 0.02 (ADR-0003). Cost: C* is biased down by one to two grid steps (n = 1 measures 0.46 vs exact 0.5 at 100k trials; n = 2, 3, 5 measure 0.46–0.48). Report this in the paper/report.
- C*(p) = smallest grid C with deterred = True.

### 2.6 Participation criterion C_max(p)

`participation_ok(p, C)` = expected revenue at (p, C) ≥ (1 − ε) · R(p, 0), where R(p, 0) = expected revenue at the **same p** with C = 0 and no shill, ε = 0.10 (configurable). Benchmarking at the same p isolates the harm the deposit causes; benchmarking at p = 0 would close the window from reveal failures alone (n = 2, C = 0 already drops below 90% of R(0, 0) near p ≈ 0.11). Also log the cutoff v̂ and mean number of joiners.
C_max(p) = largest grid C with participation_ok = True.
Decided: revenue criterion is the default; the cutoff criterion (v̂ ≤ r + δ, δ = 0.05) stays behind a config flag as a robustness check.

### 2.6b Participation timing (ADR-0002)

Config flag `participation_timing`:
- `interim` (default, §2.4): join iff (1 − p)·u(v) ≥ p·C after seeing v.
- `ex_ante`: decide before seeing v; everyone joins iff (1 − p)·E[u(V)] ≥ p·C with all rivals joining, else nobody does. E[u(V)] = ∫_r^1 u(v) dv for V ~ U[0, 1].

Pilot finding (interim): for p > 0 and C > 0 the free-reserve shill at s = v̂ earns (v̂ − r)·P(exactly one revealed joiner) > 0, so no deposit deters; the strict window is empty for all p > 0. Report this closed form as the headline and show F1 under ex-ante participation.

### 2.7 Main result

Safe window at p = {C : deterred and participation_ok}. p_max = smallest p where the window is empty.

---

## 3. Grids & runtime

| Parameter | Grid |
|---|---|
| p | 0, 0.01, …, 0.50 (51 values) |
| C | 0, 0.02, …, 1.00 (51 values) |
| s | 0, 0.005, …, 1.00 |
| v (for u(v)) | 0.5 → 1.0 step 0.01 |
| trials per cell | 20,000 pilot; 100,000 final |

Stack: Python 3.11+ managed with `uv` (`pyproject.toml`), NumPy (shill profit as an (s-grid × trials) broadcast), SciPy (`brentq`, `quad`), Matplotlib, pytest. Results as CSV. No Numba, joblib, pandas/Parquet, or SimPy unless the §6 pilot shows a real need (stdlib `concurrent.futures` first).

---

## 4. Phases

### Phase 1 — core window + deadline tradeoff (MUST, target done by Wed 12/02)

4.1 Core: everything in §2 for n ∈ {2, 3, 5}.

4.2 Deadline tradeoff:
- Per-bidder expected cost K(T) = p(T)·C + ρ·C·T with p(T) = e^(−λT).
- Closed form T* = ln(λ/ρ)/λ (valid when λ > ρ; else T* = 0). Verify numerically against the argmin of K on a T-grid.
- Re-run the window with participation `(1 − p(T))·u(v) ≥ p(T)·C + ρ·C·T` over T ∈ [0, 10] to show window size vs T.
- Report **both** the closed-form T* (minimizes bidder cost K) and the numeric T_window (maximizes window width from the T-sweep). They can differ because longer T also raises u(v); any gap is a finding.
- The shill's deposit does **not** pay the lock-up cost ρCT (simplification; ρ-scale effect).
- Paper discussion (no code): settings where long T fails — perishable goods (blockspace ~12 s, GPU slots, ad auctions), heavy-tailed or adversarial delays where p(T) does not → 0.

### Bidder-count sweep (PRE-APPROVED if pilot estimate < 30 min total)

Repeat Figure 1 for n ∈ {10, 20, 50}. Run automatically if the §6 estimate is under 30 minutes total; otherwise stop and ask. Question it answers: does the window widen or shrink as n grows (smaller b1–b2 gap lowers C*, but lower u(v) lowers C_max)? Breaking points per n go to `results/<timing>/p_max.csv`. **Limitation:** for n ≥ 20 the Monte Carlo deterrence test is unreliable. Once C ≥ s, a shill just above the reserve only loses when the top bid lands in [r, s), about twice per 100k auctions at n = 20. A sample with no such loss looks profitable with a tiny s.e., so n = 20 at p = 0, C = 1 fails on 4 of 12 seeds (n = 50: 3 of 12), although theory says the shill loses (it acts like a higher reserve, and r = 0.5 is optimal). Report large-n p_max as unreliable; exact formulas are a separate ticket.

### Phase 2 — auctioneer-controlled delays (COMMITTED, after Phase 1)

- Censor = the auctioneer (on a chain: it is, or bribes, the block producer). It can censor any honest reveal **after seeing its contents** (public mempool; worst case).
- Three forfeit regimes behind one flag `forfeit_to = burn | auctioneer | winner`:
  - **burn** (main design, ADR-0001).
  - **auctioneer**: forfeits paid to the auctioneer.
  - **winner** (the papers' rule): forfeits paid to the winner; if there is no sale, forfeits are burned.
- Expected claims to verify by case analysis + simulation:
  - Burn: censoring a real reveal never raises single-auction revenue (removing a bid weakly lowers max(b2, r) or removes the winner).
  - Auctioneer: censor every revealed bidder below the top two → revenue unchanged, +C per victim; concealing the shill becomes free ⇒ not credible for any C. (Found in testing: when C > b2 − r it is better still to censor the runner-up too, so the winner pays only r; the brute-force best subset is used.)
  - Winner: a revealed shill above all real bids wins and collects k·C from the k failed honest joiners ⇒ shill payoff in the overshoot case becomes max(price0 − C, k·C) and in the no-real-bid-≥-r case k·C; larger C makes this worse. With censorship, the auctioneer can censor everyone and collect every deposit. Honest winners also collect k·C, raising u(v).
  - Indirect effect under burn: bidders face effective p' = p + (censorship rate) → participation drops.
- Output F5 (auctioneer payoff by strategy × regime). Reuse Phase 1 code; no SimPy. `--phase 2` writes `results/f5_payoffs.csv` (regime, C, strategy, payoff, s.e.) at n = 3, p = 0.1, everyone joining, for strategies honest / shill / censor / shill + censor.
- Overlap checked: Chitra, Ferreira & Kulkarni (AFT 2024) assume censorship away and only use pay-to-winner.

### Phase 3 — uncertain p (COMMITTED, no new simulation)

- p known only to lie in [p_lo, p_hi] (default [0.02, 0.10]; sweep width).
- Robust window: C ≥ max_{p ∈ [p_lo, p_hi]} C*(p) and participation_ok at p_hi — computed from the Phase 1 CSV rows, no new simulation. Implemented exactly as the deposits that are safe at every grid p in [p_lo, p_hi] (same as the formula when each window is an interval and C_max falls as p rises). Robust breaking point = smallest p_hi with no robust deposit.
- Figure 6: known-p window vs robust window. Adaptive learning of p = future work only (do not build).

---

## 5. Outputs

All results → `results/<timing>/` with one folder per participation timing (`interim`, `ex_ante`; §2.6b): `phase1.csv` (one row per cell: n, p, C, v̂, mean joiners, revenue, revenue s.e., best s, max shill profit, deterred, participation_ok; identical for the same seed), `timing.csv` (n, p, C, runtime_s; varies run to run, so kept apart), `f2_curves.csv` (n, p, C, s, profit, s.e. for F2), `deadline.csv` (the phase1 columns plus T, one row per (T, n, C), p = p(T), lock-up cost in the join rule) and `deadline_cost.csv` (T, p, K(T)/C for F3). Figures → `figures/*.pdf` + `.png`, generated only from the CSVs (no re-simulation in plotting code).

| # | Figure | Phase |
|---|---|---|
| F1 | Safe window: C*(p) floor, C_max(p) ceiling, shaded region, p_max marked | 1 |
| F2 | Shill profit vs s for C ∈ {0.1, 0.3, 0.5}, p ∈ {0, 0.1} | 1 |
| F3 | Deadline cost K(T) with T* marked; inset/second panel: window size vs T | 1 |
| F4 | Revenue and mean joiners vs C at p = 0.1 | 1 |
| F5 | Censorship payoff table (burned vs paid) | 2 |
| F6 | Robust vs known-p window | 3 |
| F7 | F1 overlaid for each n | gated |

---

## 6. Pilot timing gate (before any large-n run)

1. Run Phase 1 at n ∈ {2, 3, 5}, 20k trials, full p × C grid. Log wall time per cell to `results/<timing>/timing.csv`.
2. Fit time ≈ a · n · trials · |s-grid| per cell; print an estimate for n ∈ {10, 20, 50} at 100k trials.
3. If the estimate is < 30 min total, run the large-n sweep and report it; otherwise **stop and report the estimate to Kabir** and wait for his go-ahead.

---

## 7. Acceptance checks (pytest, must pass before figures are trusted)

1. **Revenue closed form.** p = 0, no shill, all v ≥ r join:
   E[rev] = 2n(1 − r^(n+1))/(n + 1) − (1 − r^n). n = 2, r = 0.5 → 5/12 ≈ 0.4167. Simulation within ±0.005 at 100k trials.
2. **Single bidder C\*.** n = 1, p = 0, r = 0.5: shill profit = (s − 0.5)(1 − s − min(C, 0.5)) for s > 0.5 ⇒ C* = 0.5 exactly. Simulated C* within one grid step.
3. **p = 0 participation.** Cutoff v̂ = r for every C (no deposit is ever lost).
4. **Monotonicity.** Revenue and mean joiners non-increasing in C at fixed p > 0 (allow MC noise ≤ 2 s.e.).
5. **Deadline.** Numeric argmin of K(T) matches ln(λ/ρ)/λ within grid step.
6. **Determinism.** Same seed ⇒ identical CSV output.
7. **Burn rule.** Auctioneer payoff never includes forfeited deposits in Phase 1.
8. **Theorem 4.1 (Ferreira & Weinberg 2020).** p = 0, U[0,1], r = 0.5: simulated C* ≤ 0.5 (+ one grid step) for every n run.
9. **Example 4.1 (Ferreira & Weinberg 2020).** One bidder, value uniform on {1, 2}, reserve 1, deposit 1: max shill profit ≤ 0 (shill at 2 earns +1 when v = 2, −1 net when v = 1).
10. **Closed-form u(v).** Matches a Monte Carlo estimate within 2 s.e. on a few (p, v̂, n) points.

Reference point (not a test): for general MHR distributions the DRA can fail when collateral < the largest monopoly reserve (Ganesh & Zhang 2025); our n = 1 check reproduces C* = r = 0.5. For n ≥ 2 expect C* ≤ 0.5.

---

## 8. Repo layout

Package lives at the repo root (no nested `dra-sim/` folder). Build test-first in this order, one GitHub issue per step: (1) `pyproject.toml` + config → (2) auction + revenue test → (3) shill + n=1 / Example 4.1 / Theorem 4.1 tests → (4) participation + MC cross-check → (5) sweeps, pilot, timing gate → (6) F1, F2, F4 → (7) deadline + F3 → (8) Phase 3 F6 → (9) Phase 2 F5 → (10) large-n F7.

```
auction-simulation/
  SPEC.md  CONTEXT.md  GLOSSARY.md  README.md  pyproject.toml
  docs/adr/  docs/report.md   # report.md = final write-up, exported to PDF
  dra_sim/
    config.py         # dataclass of all parameters + phase flags
    auction.py        # vectorized outcome of a batch of auctions (given bids, failures, shill)
    shill.py          # payoff table §2.3, best-s search, deterred()
    participation.py  # u(v) estimation + fixed-point cutoff §2.4
    deadline.py       # p(T), K(T), T*
    sweeps.py         # grid runners, timing log, CSV writer
    figures.py        # F1–F7 from CSV only
    run.py            # CLI: python -m dra_sim.run --phase 1 [--pilot] [--n 2 3 5]
  tests/              # §7 checks
  results/  figures/
```

## 9. Out of scope

Re-optimizing the reserve, non-uniform value distributions, multiple shills, value-dependent p (paper discussion only), correlated failures (future work), adaptive learning of p, real networked implementation.
