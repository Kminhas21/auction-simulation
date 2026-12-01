from dra_sim.config import Config
from dra_sim.figures import make_figures
from dra_sim.sweeps import shill_curves, sweep


def test_figures_are_drawn_from_csv_only(tmp_path):
    """Seam D (smoke): figures read only the result CSVs and write PDF + PNG."""
    config = Config(trials=1_000, n_values=(2, 3), p_grid=(0.0, 0.1), C_grid=(0.0, 0.5, 1.0))
    results, figures = tmp_path / "results", tmp_path / "figures"
    sweep(config, out_dir=results, workers=1)
    shill_curves(config, n=2, out_dir=results)
    make_figures(results, figures, label="interim")
    for name in ("f1_interim", "f2_interim", "f4_interim"):
        for ext in ("pdf", "png"):
            assert (figures / f"{name}.{ext}").stat().st_size > 0
