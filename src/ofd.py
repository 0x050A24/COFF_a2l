
import subprocess
from pathlib import Path

from config import OFD_PATH


def start_ofd(out_file: Path) -> subprocess.Popen:
    """
    Start OFD2000 and return its XML output stream.
    XML is sent through stdout instead of a temporary file.
    """

    if not OFD_PATH.is_file():
        raise FileNotFoundError(
            f"OFD2000 not found: {OFD_PATH}"
        )

    if not out_file.is_file():
        raise FileNotFoundError(
            f"Input OUT file not found: {out_file}"
        )

    command = [
        str(OFD_PATH),
        "--xml",
        "--dwarf",
        "--xml_indent=0",
        "--obj_display=none",
        "--dwarf_display=none,dinfo",
        str(out_file),
    ]

    print("Starting OFD2000...")

    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=None,
    )

    return process
