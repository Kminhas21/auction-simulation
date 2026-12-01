# Model both interim and ex-ante participation

The Phase 1 pilot showed that when bidders decide to join after seeing their value (interim participation), any deposit with p > 0 makes the lowest-value bidders stay out, leaving no bids in [r, v̂). The auctioneer, who knows the equilibrium cutoff, can then place a shill at v̂ that never overshoots and so never has to be concealed: a free reserve worth (v̂ − r) · P(exactly one revealed joiner). No deposit deters it and a larger deposit widens the gap, so the strict safe window is empty for every p > 0 (it holds only at p = 0, matching Ferreira & Weinberg). We keep interim participation and report this as the headline impossibility, and add ex-ante participation (bidders commit to join before learning their value, e.g. platform membership) as the setting where no value gap opens and the deposit floor/ceiling window and p_max exist.

## Considered options

- Impossibility only, with ε-credible windows: rejected as the sole framing because p_max ≈ ε, so the window carries little information.
- Switch to ex-ante only: rejected because it hides the most original result.
- Raise the reserve to the cutoff: does not help — with any fixed reserve R and p·C > 0 the marginal joiner needs v̂ > R, so a gap [R, v̂) always remains.

## Consequences

Under ex-ante timing participation is all-or-nothing, so revenue falls off a cliff at the deposit where (1 − p)·E[u(V)] = p·C. Past that threshold we take "nobody joins" as the outcome; it is not a strict equilibrium (a lone joiner facing no rivals would gain more), but any mixed-entry equilibrium there has lower participation than the ceiling allows, so the window and p_max are unchanged.
