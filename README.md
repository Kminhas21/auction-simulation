# auction-simulation

Study of the Deferred Revelation Auction (Ferreira & Weinberg, EC 2020) when honest bidders' reveals can fail with probability p. It finds the safe deposit window: deposits large enough to deter the auctioneer's shill bid but small enough that honest bidders still join, and the failure rate p_max at which that window closes. Phase 1 (the window) uses exact formulas; Phase 2 (censorship) uses Monte Carlo. See `SPEC.md` for the model and `GLOSSARY.md` for terms.

## Run

```sh
uv sync
uv run pytest                                   # acceptance checks
uv run python -m dra_sim.run --n 2 --p 0.1      # one cell
uv run python -m dra_sim.run --phase 1 --pilot  # Phase 1 grid, both participation timings (20k trials)
uv run python -m dra_sim.run --phase 1 --large-n  # final run, plus n = 10, 20, 50 if under 30 min
uv run python -m dra_sim.run --phase 2          # censorship x forfeit regimes
uv run python -m dra_sim.figures                # figures/*.pdf + .png from results/*.csv
```

## Layout

- `dra_sim/`: simulation (`shill.py`, `participation.py`, `deadline.py`, `robust.py`, `censorship.py`, `sweeps.py`, `figures.py`, `run.py`)
- `tests/`: pytest acceptance checks (SPEC §7)
- `docs/adr/`: design decisions
