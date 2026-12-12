"""Checks that the launchd schedule points at this checkout and can find claude."""

import plistlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLIST = ROOT / "scripts" / "com.problem-scout.daily.plist"
RUN_SCRIPT = ROOT / "scripts" / "run_daily.sh"


def load_plist():
    with PLIST.open("rb") as handle:
        return plistlib.load(handle)


def test_plist_paths_point_at_this_checkout():
    plist = load_plist()

    assert Path(plist["WorkingDirectory"]) == ROOT
    assert Path(plist["ProgramArguments"][1]) == RUN_SCRIPT
    assert RUN_SCRIPT.exists()
    for key in ("StandardOutPath", "StandardErrorPath"):
        assert Path(plist[key]).parent == ROOT / "data"


def test_plist_runs_daily_at_six():
    assert load_plist()["StartCalendarInterval"] == {"Hour": 6, "Minute": 0}


def test_run_script_adds_claude_folder_to_path():
    script = RUN_SCRIPT.read_text(encoding="utf-8")
    assert '$HOME/.local/bin' in script
    assert script.index("export PATH") < script.index("exec ")
