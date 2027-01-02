"""Legacy v0.x spec check delegation."""
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent


def check_legacy(spec_dir):
    spec_path = Path(spec_dir)
    if not spec_path.is_dir():
        print(f"ERROR: legacy spec directory not found: {spec_path}", file=sys.stderr)
        return 2
    scripts = SKILL_ROOT / "legacy" / "scripts"
    verify = scripts / "verify-spec-outputs.sh"
    diff = scripts / "spec-diff.py"
    if not verify.is_file() or not diff.is_file():
        print("ERROR: legacy verifier tools are missing from legacy/scripts", file=sys.stderr)
        return 2
    v = subprocess.run(["bash", str(verify), str(spec_path)],
                       capture_output=True, text=True, check=False)
    if v.stdout:
        sys.stdout.write(v.stdout)
    if v.stderr:
        sys.stderr.write(v.stderr)
    d = subprocess.run([sys.executable, str(diff), str(spec_path)],
                       capture_output=True, text=True, check=False)
    if d.stdout:
        sys.stdout.write(d.stdout)
    if d.stderr:
        sys.stderr.write(d.stderr)
    if v.returncode == 2 or d.returncode == 2:
        return 2
    if v.returncode != 0 or d.returncode != 0:
        return 1
    return 0
