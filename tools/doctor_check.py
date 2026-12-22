"""Phase 0 check: the skill's doctor with --guard and the smoke command, runnable from any shell.

`python -X utf8 tools/doctor_check.py`: no "$(...)" in the command itself, so a harness without a POSIX shell can
run it too. The smoke boots the original disc along tools/routes/boot.txt and must end on a drawn screen.
"""
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from skill import SCRIPTS

REPO = Path(__file__).resolve().parents[1]
SMOKE = ('python -X utf8 "$(python tools/skill.py)/scripts/emu.py" '
         '"rom/Haunted Junction - Seitokai Badge o Oe! (Japan).cue" --out work/qa/smoke_jp '
         '--route tools/routes/boot.txt --smoke')

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "doctor.py"), str(REPO),
                             "--guard", "--smoke", SMOKE], cwd=REPO).returncode)
