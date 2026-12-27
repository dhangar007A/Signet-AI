import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
frontend = root / "frontend"
if __name__ == "__main__":
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(root / "requirements.txt")],
        check=True,
    )
    npm = "npm.cmd" if os.name == "nt" else "npm"
    if not (frontend / "node_modules").exists():
        subprocess.run([npm, "ci"], cwd=frontend, check=True)
    subprocess.run([npm, "run", "build"], cwd=frontend, check=True)
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000)
