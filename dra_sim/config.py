"""All model parameters in one place (SPEC §2.1), with their defaults.

Units: values, prices, and deposits share one unit (fraction of max value).
"""

from dataclasses import dataclass, field

import numpy as np


def _grid(stop, step):
    return tuple(np.round(np.arange(0, stop + step / 2, step), 6))


@dataclass(frozen=True)
class Config:
    r: float = 0.5           # reserve price (Myerson-optimal for U[0,1])
    lam: float = 1.0         # reveal delay ~ Exp(lam), so p(T) = exp(-lam * T); T is
                             # not stored: the deadline ticket converts between T and p
    rho: float = 0.01        # cost per unit time of a locked deposit
    lockup_T: float = 0.0    # deadline variant: joiners also pay rho * C * lockup_T
    eps: float = 0.10        # participation_ok: revenue >= (1 - eps) * R(p, C=0)
    participation_rule: str = "revenue"  # or "cutoff": ok iff v_hat <= r + delta
    delta: float = 0.05
    participation_timing: str = "interim"  # or "ex_ante" (ADR-0002): join before seeing v
    forfeit_to: str = "burn"  # Phase 2: or "auctioneer" / "winner" (ADR-0001)
    deter_z: float = 3.0     # deterred iff every shill profit <= deter_z s.e. (ADR-0003)
    seed: int = 2026         # common random numbers across all grid cells
    trials: int = 20_000     # auctions per cell (pilot; final runs use 100_000)
    n_values: tuple = (2, 3, 5)
    p_grid: tuple = field(default_factory=lambda: _grid(0.5, 0.01))
    C_grid: tuple = field(default_factory=lambda: _grid(1.0, 0.02))
    T_grid: tuple = field(default_factory=lambda: _grid(10.0, 0.25))  # deadline sweep
