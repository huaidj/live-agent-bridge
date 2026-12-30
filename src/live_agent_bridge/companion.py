"""Stage the complete, version-matched Max device without changing an open Set."""

import shutil
import tempfile
from importlib.resources import files
from pathlib import Path

from .m4l import DEVICE_NAME
from .paths import default_user_library

FILES = ("LOM_API_Bridge.amxd", "LOM_API_Bridge.maxpat", "node_bridge.js", "bridge_panel.js",
         "max_lom_runtime.js", "lom_schema.json", "LICENSE")


def install_max(user_library=None, destination=None) -> Path:
    library = Path(user_library).expanduser() if user_library else default_user_library()
    if not destination and not library.is_dir():
        raise ValueError("User Library not found. Supply --user-library or --destination.")
    folder = Path(destination).expanduser() if destination else library / "Presets/MIDI Effects" / DEVICE_NAME
    src = files("live_agent_bridge").joinpath("companion")
    if not src.is_dir():  # source / editable checkout
        src = Path(__file__).resolve().parents[2] / "companion" / DEVICE_NAME
    payload = {name: src.joinpath(name).read_bytes() for name in FILES}
    if folder.is_symlink():
        raise ValueError("Refusing symlink destination")
    if folder.exists():
        if all(not (folder / name).is_symlink() and (folder / name).is_file()
               and (folder / name).read_bytes() == data for name, data in payload.items()):
            return folder
        raise ValueError("Existing companion differs. Choose an unused --destination.")
    folder.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=folder.parent))
    try:
        for name, data in payload.items():
            (stage / name).write_bytes(data)
        stage.rename(folder)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return folder
