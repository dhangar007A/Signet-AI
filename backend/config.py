import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
if os.getenv("SIGNET_CHILD") != "1":
    load_dotenv(ROOT / ".env")
ON_VERCEL = os.getenv("VERCEL") == "1"
DATABASE = os.getenv("MESH_DB", ":memory:" if ON_VERCEL else str(ROOT / "mesh.db"))
MIN_TRUST = 0.15
WINDOW = 300
