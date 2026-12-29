"""Include the companion fixture in offline CI where Node is available."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest


def test_native_panel_contract():
    node = shutil.which("node")
    if node is None:
        if os.environ.get("GITHUB_ACTIONS") == "true":
            pytest.fail("Node is required to verify the panel in GitHub Actions")
        pytest.skip("Node is required for the Max panel fixture")
    subprocess.run([node, "--test", str(Path(__file__).with_name("bridge_panel.cjs"))], check=True, timeout=30)
