"""Recalculate an .xlsx with LibreOffice and save it, as Claude does in claude.ai before handing
a sheet back. Run it with a Python that can import uno (LibreOffice's own on Windows, the system
python3 with python3-uno on Linux), not with the test runner's Python.

Usage: <python with uno> libreoffice_recalculate.py <soffice> <in.xlsx> <out.xlsx>
"""
import os
import socket
import subprocess
import sys
import tempfile
import time

import uno
from com.sun.star.beans import PropertyValue

STARTUP_SECONDS = 120
SHUTDOWN_SECONDS = 30
XLSX_FILTER = "Calc MS Excel 2007 XML"


def property_value(name, value):
    prop = PropertyValue()
    prop.Name, prop.Value = name, value
    return prop


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def connect(port):
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    deadline = time.monotonic() + STARTUP_SECONDS
    while True:
        try:
            return resolver.resolve(f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext")
        except Exception:
            if time.monotonic() > deadline:
                raise
            time.sleep(1)


def recalculate(soffice, source, output):
    port = free_port()
    with tempfile.TemporaryDirectory() as profile:
        office = subprocess.Popen([soffice, "--headless", "--invisible", "--nologo", "--norestore",
                                   f"-env:UserInstallation={uno.systemPathToFileUrl(profile)}",
                                   f"--accept=socket,host=127.0.0.1,port={port};urp;"])
        try:
            context = connect(port)
            desktop = context.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", context)
            document = desktop.loadComponentFromURL(uno.systemPathToFileUrl(os.path.abspath(source)),
                                                    "_blank", 0, (property_value("Hidden", True),))
            document.calculateAll()
            document.storeToURL(uno.systemPathToFileUrl(os.path.abspath(output)),
                                (property_value("FilterName", XLSX_FILTER),))
            document.close(True)
            try:
                desktop.terminate()
            except Exception:
                pass   # LibreOffice closes the connection as it quits
            office.wait(timeout=SHUTDOWN_SECONDS)
        finally:
            if office.poll() is None:
                office.kill()


if __name__ == "__main__":
    recalculate(*sys.argv[1:4])
