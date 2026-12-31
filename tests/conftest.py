#
# Pytest fixtures
#

from .qemu import QemuTarget

from pathlib import Path

import pytest


@pytest.fixture
def target(request, tmp_path):
    with QemuTarget(
        elf=Path(request.param),
        work_dir=tmp_path,
    ) as instance:
        yield instance
