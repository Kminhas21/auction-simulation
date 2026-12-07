# Count a shill as profitable only above 3 standard errors

**Status: superseded by ADR-0004 (exact deterrence).** Kept as history.

Deterrence is a Monte Carlo test: a cell is deterred when no shill bid s earns a profit statistically above zero. Near the reserve the true profit is almost exactly zero (r = 0.5 is the revenue-best reserve for U[0,1], so a shill at s = 0.505 is first-order neutral), and each cell tests about 200 shill bids. At 2 standard errors one of them crosses the bar by luck now and then: in the final 100k run, ex-ante n = 3 at p = 0.05 failed at 2.01 s.e. (11 of 12 other seeds pass), which cut its p_max from 0.13 to 0.02. Because p_max is the *first* p with an empty window, one false alarm anywhere ends the sweep early. We therefore use 3 standard errors (`Config.deter_z`).

## Considered options

- **Profit floor (profit > 2 s.e. and > 0.001).** Rejected: shills just below C = 0.5 earn real but tiny profits (0.0004–0.001), so a floor moves C* to 0.42–0.44, three to four grid steps below the exact 0.5.
- **Keep 2 s.e. and caveat it.** Rejected: results would depend on the seed.

## Consequences

- C* is biased down by one to two grid steps (0.46–0.48 against the exact 0.5). The report states this.
- Noise has now caused three separate problems in this project (a free-reserve test that picked the wrong grid point, empty auctions counting as deterred, and this false alarm). Any new rule built on a Monte Carlo yes/no answer should be checked across several seeds before its numbers are trusted.
- 3 s.e. does not fix rare-event noise. For n >= 20 the shill's loss comes from events seen about twice per 100k auctions; when a sample has none, the estimated s.e. is far too small and the shill looks profitable (n = 20: 4 of 12 seeds fail at p = 0, C = 1, at up to 4.6 s.e.). Large-n deterrence is reported as unreliable, and replacing Monte Carlo with exact formulas where they exist is tracked as its own ticket.
