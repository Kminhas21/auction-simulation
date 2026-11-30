from dra_sim.run import main


def test_cli_prints_revenue_for_one_cell(capsys):
    main(["--n", "2", "--p", "0.1"])
    out = capsys.readouterr().out
    assert "n=2 p=0.1 revenue=" in out  # wiring only; correctness is tested in test_cell
