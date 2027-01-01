#
# Pytest fixtures
#

from .qemu import QemuTarget

from pathlib import Path

import pytest
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build" / "tests"


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session):
    if session.config.option.collectonly:
        return

    if os.environ.get("PYTEST_XDIST_WORKER"):
        return

    subprocess.run([
        "cmake",
        "-S", str(ROOT / "tests" / "target"),
        "-B", str(BUILD_DIR),
        "-G", "Ninja",
    ], check=True)

    subprocess.run([
        "cmake",
        "--build", str(BUILD_DIR),
        "--parallel",
    ], check=True)


@pytest.fixture
def target(request, tmp_path):
    with QemuTarget(
        elf=Path(request.param),
        work_dir=tmp_path,
        # Explicitly request 128MiB of RAM
        memory="128M"
    ) as instance:
        yield instance
