"""Put the spectraltools modules on the path; they need RAD_DIR and an output folder at import."""
import os
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
os.environ.setdefault("RAD_DIR", str(TOOLS.parent))
(TOOLS / "output").mkdir(exist_ok=True)
