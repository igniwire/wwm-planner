"""Recalculate an .xlsx with LibreOffice and save it, as Claude does in claude.ai before reading a
sheet or handing it back. Run it with a Python that can import uno (LibreOffice's own on Windows,
the system python3 with python3-uno on Linux), not with the test runner's Python.

LibreOffice's own save rewrites the whole file (the calculated-cell guard keeps working but its
formula becomes 0): use the output to check values, not to hand a sheet to a player. In claude.ai,
the xlsx skill's recalc.py writes only the computed values into the original file.

Usage: <python with uno> libreoffice_recalculate.py <soffice> <in.xlsx> <out.xlsx>
"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import suppress
from typing import Any

import uno
from com.sun.star.beans import PropertyValue

STARTUP_SECONDS = 120
SHUTDOWN_SECONDS = 30
RETRY_SECONDS = 1
XLSX_FILTER = "Calc MS Excel 2007 XML"
# LibreOffice listens on a named pipe, not a port: a unique name cannot be taken by another
# program between choosing it and LibreOffice opening it, as a free port could.
PIPE_PREFIX = "wwm-recalculate-"


class LibreOfficeFailed(RuntimeError):
    """LibreOffice exited or did not answer before the sheet was saved."""


def property_value(name: str, value: Any) -> PropertyValue:
    prop = PropertyValue()
    prop.Name, prop.Value = name, value
    return prop


def connect(pipe: str, office: subprocess.Popen) -> Any:
    """The LibreOffice component context; stops at once if LibreOffice already exited."""
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    deadline = time.monotonic() + STARTUP_SECONDS
    while True:
        try:
            return resolver.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
        except Exception:
            if office.poll() is not None:
                raise LibreOfficeFailed(f"LibreOffice exited with code {office.returncode} "
                                        f"while starting") from None
            if time.monotonic() > deadline:
                raise LibreOfficeFailed(f"LibreOffice did not answer in {STARTUP_SECONDS} s") from None
            time.sleep(RETRY_SECONDS)


def save_recalculated(context: Any, source: str, output: str) -> None:
    desktop = context.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", context)
    document = desktop.loadComponentFromURL(uno.systemPathToFileUrl(os.path.abspath(source)),
                                            "_blank", 0, (property_value("Hidden", True),))
    document.calculateAll()
    document.storeToURL(uno.systemPathToFileUrl(os.path.abspath(output)),
                        (property_value("FilterName", XLSX_FILTER),))
    document.close(True)
    with suppress(Exception):   # LibreOffice closes the connection as it quits
        desktop.terminate()


def stop_process_tree(office: subprocess.Popen) -> None:
    """soffice starts soffice.bin. On Linux (CI) soffice is a launcher whose soffice.bin outlives
    it, holding the temporary profile, so the whole process group is killed. On Windows killing
    soffice.exe already takes soffice.bin down (checked 2026-12-07); /T is a safeguard."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(office.pid)], capture_output=True)
    else:
        os.killpg(office.pid, signal.SIGKILL)
    office.wait()


def recalculate(soffice: str, source: str, output: str) -> None:
    pipe = PIPE_PREFIX + uuid.uuid4().hex
    profile = tempfile.mkdtemp()
    try:
        office = subprocess.Popen([soffice, "--headless", "--invisible", "--nologo", "--norestore",
                                   f"-env:UserInstallation={uno.systemPathToFileUrl(profile)}",
                                   f"--accept=pipe,name={pipe};urp;"],
                                  start_new_session=os.name != "nt")
        try:
            save_recalculated(connect(pipe, office), source, output)
            # The sheet is saved: a slow shutdown is not a failure (finally kills it).
            with suppress(subprocess.TimeoutExpired):
                office.wait(timeout=SHUTDOWN_SECONDS)
        finally:
            if office.poll() is None:
                stop_process_tree(office)
    finally:
        # A profile LibreOffice still holds must not turn a saved sheet into a failure (and
        # LibreOffice's own Python, 3.8 on Windows, has no TemporaryDirectory(ignore_cleanup_errors)).
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    recalculate(*sys.argv[1:4])
