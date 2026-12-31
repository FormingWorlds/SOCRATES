"""Sort of SOCRATES that puts the absorption of a band, and the temperatures of a gas pair, in increasing order (map_heap_func.f90)."""
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ["src/modules_core/realtype_rd.F90", "src/general/map_heap_func.f90", "spectraltools/tests/sort_map.f90"]


def test_map_puts_each_list_in_order(tmp_path):
    """Each index appears once, and the values at these indices increase: random, equal, sorted and reversed lists of 0 to 1,000 values."""
    if shutil.which("gfortran") is None:
        pytest.skip("gfortran is not installed")
    subprocess.run(["gfortran", "-O1", "-fcheck=all", "-J", str(tmp_path), "-o", "run", *[str(ROOT / s) for s in SOURCES]], cwd=tmp_path, check=True)
    rng = np.random.default_rng(2)
    lists = [np.array(x, dtype=float) for x in ([], [5], [2, 1], [1, 1, 1], range(50), range(50, 0, -1))]
    lists += [10 ** rng.uniform(-40, 5, n) for n in (3, 10, 99, 1000)]        # absorption over many decades
    lists += [rng.integers(0, 5, 200).astype(float)]                          # many equal values
    lists += [1.0 + rng.permutation(100) * 1e-12]                             # differences below single precision
    text = "\n".join(f"{len(x)}\n" + " ".join(f"{v:.17g}" for v in x) for x in lists)
    done = subprocess.run(["./run"], input=text, capture_output=True, text=True, check=True, cwd=tmp_path)
    maps = [np.array(line.split(), dtype=int) for line in done.stdout.splitlines()]
    assert [m[0] for m in maps] == [len(x) for x in lists]
    for values, (_, *order) in zip(lists, maps):
        assert sorted(order) == list(range(1, len(values) + 1))
        assert np.all(np.diff(values[np.array(order, dtype=int) - 1]) >= 0)
