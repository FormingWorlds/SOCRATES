"""Put the spectraltools modules on the path; they need RAD_DIR and an output folder at import."""
import os
import sys
import tempfile
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
os.environ.setdefault("RAD_DIR", str(TOOLS.parent))
(TOOLS / "output").mkdir(exist_ok=True)


@pytest.fixture
def short_path():
    """Folder with a short name, as the programs of SOCRATES keep 80 to 256 characters of a path."""
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="st") as folder:
        yield Path(folder)
