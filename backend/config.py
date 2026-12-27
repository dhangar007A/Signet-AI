import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
if os.getenv("SIGNET_CHILD") != "1":
    load_dotenv(ROOT / ".env")
DATABASE = os.getenv("MESH_DB", str(ROOT / "mesh.db"))
MIN_TRUST = 0.15
WINDOW = 300
