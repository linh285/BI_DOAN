from pathlib import Path
import subprocess

base = Path(__file__).resolve().parent
folder = base / ".runtime"
folder.mkdir(exist_ok=True)
command = [
    "docker",
    "compose",
    "-f",
    "docker-compose.yml",
    "run",
    "--rm",
    "-T",
    "--no-deps",
    "--entrypoint",
    "python",
    "mage",
    "-",
]
pending = folder / "History.tmp"
with pending.open("wb") as output:
    subprocess.run(
        command,
        input=(base / "historical_month.py").read_bytes(),
        stdout=output,
        cwd=base.parent,
        check=True,
    )
pending.replace(folder / "History.csv")
