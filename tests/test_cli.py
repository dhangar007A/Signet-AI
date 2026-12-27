from pathlib import Path
import json
import subprocess
import sys


def test_offline_round_trip(tmp_path):
    root = Path(__file__).resolve().parents[1]
    path = tmp_path / "signed-quiz.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/run_attacks.py",
            "--demo",
            "--json",
            "--export",
            str(path),
        ],
        cwd=root,
        capture_output=True,
        check=True,
    )
    issuer = json.loads(result.stdout)["teamwork"]["coordinator"]
    command = [sys.executable, root / "scripts/verify.py", path, "--issuer", issuer]
    proof = subprocess.run(command, cwd=tmp_path, capture_output=True, check=True)
    assert json.loads(proof.stdout)["signatures"] == 7
    data = json.loads(path.read_text(encoding="utf8"))
    data["quiz"]["questions"][0]["answer"] = 3
    path.write_text(json.dumps(data), encoding="utf8")
    rejection = subprocess.run(command, cwd=tmp_path, capture_output=True)
    assert rejection.returncode == 1
    assert json.loads(rejection.stdout)["reason"] == "ARTIFACT_CHANGED"
    assert not list(tmp_path.glob("*.db"))
