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

from json import dumps
from pathlib import Path
from subprocess import Popen
from time import monotonic, sleep

from pygdbmi.gdbcontroller import GdbController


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
        try:
            self._launch_qemu()
            self._connect_gdb()
        except BaseException:
            self.close()
            raise

        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def close(self) -> None:
        try:
            if self._gdb is not None:
                self._gdb.exit()
                self._gdb = None
        finally:
            if self._process is not None:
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
        if self._process is None:
            raise RuntimeError("QEMU has not been launched")

        # QEMU creates the GDB socket asynchronously after launch.
        deadline = monotonic() + 5
        while not self.gdb_socket.exists():
            if self._process.poll() is not None:
                raise RuntimeError("QEMU exited before opening the GDB socket")
            if monotonic() >= deadline:
                raise TimeoutError("Timed out waiting for the QEMU GDB socket")
            sleep(0.01)

        self._gdb = GdbController(command=["riscv64-unknown-elf-gdb",
                                           "--quiet",
                                           "--nx",
                                           "--interpreter=mi2",
                                           str(self.elf)])
        self._gdb_command(f"-target-select remote {self.gdb_socket}",
                          expected="connected")

    def _gdb_command(self, command: str, expected: str = "done"):
        if self._gdb is None:
            raise RuntimeError("GDB is not connected")

        for response in self._gdb.write(command, timeout_sec=5):
            if response["type"] == "result":
                if response["message"] != expected:
                    raise RuntimeError(
                        f"GDB command failed: {command}: {response['payload']}"
                    )
                return response["payload"]

        raise RuntimeError(f"No GDB result for command: {command}")

    def break_at_function(self, symbol):
        """Set a breakpoint at a given function."""
        self._gdb_command(f"-break-insert {symbol}")

    def run_until(self, symbol: str, timeout: float = 5.0) -> None:
        breakpoint = self._gdb_command(f"-break-insert -h -t {symbol}")
        number = breakpoint["bkpt"]["number"]

        self._gdb.write("-exec-continue", read_response=False)
        deadline = monotonic() + timeout

        while (remaining := deadline - monotonic()) > 0:
            responses = self._gdb.get_gdb_response(
                timeout_sec=remaining,
                raise_error_on_timeout=False,
            )

            for response in responses:
                if response["message"] == "error":
                    raise RuntimeError(response["payload"])

                if response["message"] == "stopped":
                    payload = response["payload"]

                    if payload.get("bkptno") == number:
                        return

                    raise RuntimeError(f"Unexpected stop: {payload}")

        raise TimeoutError(f"Timed out waiting for {symbol}")

    """
        Call an inferior function through the debugger
    """
    def call(self, symbol: str, *args: int | str | None) -> int | None:
        arguments = ", ".join(
            hex(arg) if isinstance(arg, int) else arg
            for arg in args if arg is not None
        )
        expression = f"{symbol}({arguments})"
        result = self._gdb_command(
            f"-data-evaluate-expression {dumps(expression)}"
        )

        value = result["value"]
        if value == "void":
            return None
        if value in ("true", "false"):
            return int(value == "true")

        # GDB can append a symbol name to a pointer return value.
        return int(value.split(maxsplit=1)[0], 0)

    """
        Get a list of all the registers on the target
    """
    def get_all_register_names(self) -> list[str]:
        return self._gdb_command("-data-list-register-names")['register-names']

    def set_register_value(self, register_name: str, value: int):
        expression = f"-data-evaluate-expression \"${register_name} = {hex(value)}\""
        return self._gdb_command(expression)

    def get_register_value(self, register_name: str) -> int | None:
        registers = self.get_all_register_names()
        if register_name not in registers:
            print(f"register {register_name} not in registers!")
            return None

        register_number = registers.index(register_name)
        result = self._gdb_command(f"-data-list-register-values x {register_number}")
        return int(result["register-values"][0]["value"], 16)

    def _read_memory(self, address: int | str, size: int) -> int:
        expression = hex(address) if isinstance(address, int) else address
        result = self._gdb_command(f"-data-read-memory-bytes {dumps(expression)} {size}")

        # GDB may return multiple blocks for a single memory read.
        data = bytearray()
        blocks = sorted(result["memory"], key=lambda block: int(block["offset"], 16))
        for block in blocks:
            if int(block["offset"], 16) != len(data):
                raise RuntimeError(f"Incomplete memory read at {expression}")
            data.extend(bytes.fromhex(block["contents"]))

        if len(data) != size:
            raise RuntimeError(f"Incomplete memory read at {expression}")

        # The RV64 kernel uses little-endian memory.
        return int.from_bytes(data, byteorder="little")

    def read8_at_symbol(self, symbol: str) -> int:
        return self._read_memory(f"&{symbol}", 1)

    def read8_at_address(self, address: int | str) -> int:
        return self._read_memory(address, 1)

    def read16_at_symbol(self, symbol: str) -> int:
        return self._read_memory(f"&{symbol}", 2)

    def read16_at_address(self, address: int | str) -> int:
        return self._read_memory(address, 2)

    def read32_at_symbol(self, symbol: str) -> int:
        return self._read_memory(f"&{symbol}", 4)

    def read32_at_address(self, address: int | str) -> int:
        return self._read_memory(address, 4)

    def read64_at_symbol(self, symbol: str) -> int:
        return self._read_memory(f"&{symbol}", 8)

    def read64_at_address(self, address: int | str) -> int:
        return self._read_memory(address, 8)
