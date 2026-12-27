"""Run the portfolio checks without credentials or external services."""
from pathlib import Path
import hashlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
QUALITY = ROOT / "02-crm-data-quality"


def fingerprints(paths):
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths}


def run(*command):
    print("\n>", " ".join(map(str, command)), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main():
    files = sorted((QUALITY / "data").glob("*.csv")) + sorted(
        p for p in (QUALITY / "outputs").iterdir() if p.is_file())
    before = fingerprints(files)
    run(sys.executable, "02-crm-data-quality/run_analysis.py")
    run(sys.executable, "-m", "unittest", "discover", "-s", "02-crm-data-quality/tests", "-v")
    run(sys.executable, "-m", "unittest", "discover", "-s", "01-lead-to-crm-automation/tests", "-v")
    for suite in sorted((ROOT / "01-lead-to-crm-automation/tests").glob("*.test.mjs")):
        run("node", "--test", str(suite.relative_to(ROOT)))
    run(sys.executable, "-m", "unittest", "discover", "-s", "04-local-demo/tests", "-v")
    run(sys.executable, "scripts/check_repository.py")
    if before != fingerprints(files):
        raise RuntimeError("Input or committed output bytes changed during verification")
    print("\nPASS: all listed suites and input/output integrity checks")


if __name__ == "__main__":
    main()
