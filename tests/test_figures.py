from dra_sim.config import Config
from dra_sim.deadline import deadline_sweep
from dra_sim.figures import make_figures
from dra_sim.sweeps import shill_curves, sweep


def test_figures_are_drawn_from_csv_only(tmp_path):
    """Smoke: figures read only the result CSVs and write PDF + PNG."""
    config = Config(trials=1_000, n_values=(2, 3), p_grid=(0.0, 0.1), C_grid=(0.0, 0.5, 1.0),
                    T_grid=(0.0, 2.0, 5.0))
    results, figures = tmp_path / "results", tmp_path / "figures"
    sweep(config, out_dir=results, workers=1)
    shill_curves(config, n=2, out_dir=results)
    deadline_sweep(config, out_dir=results, workers=1)
    make_figures(results, figures, label="interim")
    for name in ("f1_interim", "f2_interim", "f3_interim", "f4_interim", "f6_interim", "f7_interim"):
        for ext in ("pdf", "png"):
            assert (figures / f"{name}.{ext}").stat().st_size > 0


def test_f7_overlays_base_and_large_n_windows_from_csv(tmp_path):
    from dra_sim.figures import f7_bidder_count

    config = Config(trials=1_000, p_grid=(0.0, 0.1), C_grid=(0.0, 0.5, 1.0))
    sweep(config, n_values=(2, 3), out_dir=tmp_path / "res", workers=1)
    sweep(config, n_values=(10,), out_dir=tmp_path / "res" / "large_n", workers=1)
    ns = f7_bidder_count(tmp_path / "res", tmp_path / "figs", label="interim")
    assert ns == [2, 3, 10]  # every n run is overlaid
    assert (tmp_path / "figs" / "f7_interim.png").stat().st_size > 0
