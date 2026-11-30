# Burn forfeited deposits instead of paying the winner

Both Ferreira & Weinberg (EC 2020) and Chitra, Ferreira & Kulkarni (AFT 2024) pay a non-revealer's deposit to the auction winner. That is safe when every non-reveal is a conceal (p = 0), but once honest reveals can fail, a revealed shill that tops the real bids becomes the winner and collects every crashed bidder's deposit (k·C) — an attack that grows with the deposit meant to stop it. Paying the auctioneer is worse: concealing a shill becomes free and censoring losing bidders becomes pure profit. We therefore burn forfeited deposits (nobody receives them), so neither the auctioneer nor any identity it controls gains from a non-reveal.

## Consequences

- The shill's cost of concealing is the same as under pay-to-winner, so the deterrence threshold logic of the papers carries over.
- Honest bidders get no bonus from rivals' failures, so participation is a bit lower than under pay-to-winner.
- Pay-to-winner and paid-to-auctioneer are kept as comparison regimes in Phase 2, not as the main design.
