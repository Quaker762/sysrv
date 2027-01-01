#
# QEMU Target Python wrapper
#
# This allows interaction with a QEMU target via the GDB RSP
# using pygdbmi as the wrapper. This way, we have programmatic
# control over the QEMU target using GDB without needing to implement
# a full blown GDB RSP ourselves
#
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Jesse Buhagiar
#

from pygdbmi.gdbcontroller import GdbController
from pathlib import Path
from subprocess import Popen


class QemuTarget:

    """
        Class constructor. Sets up the QEMU Target for launch
    """
    def __init__(
        self,
        elf: Path,
        work_dir: Path,
        memory: str = "128M",
        cpu_count: int = 1,
        bios: str = "default",
        target: str = "riscv64"
    ) -> None:
        self.elf = elf.resolve(strict=True)
        self.memory = memory
        self.cpu_count = cpu_count
        self.bios = bios
        self.target = target

        self.gdb_socket = work_dir / "gdb.sock"
        self.qmp_socket = work_dir / "qmp.sock"
        self.serial_socket = work_dir / "serial.sock"

        self._process: Popen | None = None
        self._gdb: GdbController | None = None

    def __enter__(self) -> "QemuTarget":
        self._launch_qemu()

        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def close(self) -> None:
        # Make sure the process was actually spawned
        if self._process is not None:
            # If the process is dead (we can't poll it) then close
            if self._process.poll() is None:
                self._process.kill()

            self._process.wait(timeout=5)

    def _launch_qemu(self):
        # Construct the QEMU bin name from the target name
        qemu_bin_name = f"qemu-system-{self.target}"

        # Launch QEMU
        self._process = Popen([qemu_bin_name,
                               "-machine",
                               "virt",
                               "-bios",
                               f"{self.bios}",
                               "-smp",
                               f"{self.cpu_count}",
                               "-kernel",
                               f"{self.elf}",
                               "-serial",
                               f"unix:{self.serial_socket},server=on,wait=off",
                               "-qmp",
                               f"unix:{self.qmp_socket},server=on,wait=off",
                               "-chardev",
                               f"socket,path={self.gdb_socket},server=on,wait=off,id=gdb0",
                               "-gdb",
                               "chardev:gdb0",
                               "-S",
                               "-m",
                               f"{self.memory}",
                               "-nographic"])

        # Make sure the process actually spawned
        if self._process.poll() is not None:
            raise RuntimeError("QEMU failed to launch")

        return self

    def _connect_gdb(self):
        self._gdb = GdbController(command=["riscv64-unknown-elf-gdb",
                                           "--quiet",
                                           "--nx",
                                           "--interpreter=mi2",
                                           str(self.elf)])

    """
        Set a breakpoint at a given function
    """
    def break_at_function(self, symbol):
        self._gdb.write(f"-break-insert {symbol}")
