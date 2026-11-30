"""Who joins the auction (SPEC §2.4, §2.6).

Rule in plain English: a bidder who knows their value v joins iff the expected
gain beats the expected forfeit: (1 - p) * u(v) >= p * C. Here u(v) is the
expected surplus of a bidder whose reveal arrives. Low-value bidders drop out
first, because p * C is the same for everyone while u(v) is tiny near the
reserve. Bidders assume no shill (a deterred auctioneer does not shill).

u(v) comes from the payoff identity: in a second-price auction with reserve r,
surplus = integral from r to v of the chance of winning at that bid. One rival
beats a bid x only if it joined (value >= cutoff), its reveal arrived, and its
value is above x, so it fails to beat x with chance
    G(x) = 1 - (1 - p) * (1 - max(x, cutoff)),
and with n - 1 independent rivals the chance of winning at x is G(x)^(n - 1).
"""


def expected_surplus(v, n, p, cutoff, r):
    """u(v): exact integral of G(x)^(n-1) from r to v (0 if v <= r)."""
    if v <= r:
        return 0.0
    m = n - 1
    g_flat = 1 - (1 - p) * (1 - cutoff)  # G is constant below the cutoff
    flat = (min(v, cutoff) - r) * g_flat**m if cutoff > r else 0.0
    if v <= cutoff:
        return flat
    if p == 1:  # no rival ever shows up
        return flat + (v - cutoff)
    # above the cutoff G is linear in x with slope (1 - p)
    rise = (1 - (1 - p) * (1 - v)) ** (m + 1) - g_flat ** (m + 1)
    return flat + rise / ((m + 1) * (1 - p))
