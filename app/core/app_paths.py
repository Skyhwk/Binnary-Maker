from __future__ import annotations

from pathlib import Path
import os
import shutil


APP_DIR_NAME = "Binary R-W"


def get_runtime_profiles_dir(default_profiles_dir: Path) -> Path:
    """
    Return writable profiles directory.
    - Portable/dev mode: use app/profiles
    - Installed mode (Program Files): use ProgramData/Binary R-W/profiles
    """
    base_dir = default_profiles_dir.parent
    if os.access(base_dir, os.W_OK):
        target = default_profiles_dir
    else:
        program_data = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
        target = program_data / APP_DIR_NAME / "profiles"

    target.mkdir(parents=True, exist_ok=True)
    _seed_default_profiles(default_profiles_dir, target)
    return target


def _seed_default_profiles(source_dir: Path, target_dir: Path) -> None:
    if not source_dir.exists():
        return
    for profile in source_dir.glob("*.json"):
        dst = target_dir / profile.name
        if not dst.exists():
            shutil.copy2(profile, dst)
