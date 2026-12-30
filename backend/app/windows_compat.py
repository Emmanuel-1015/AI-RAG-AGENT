"""Let SQLAlchemy run when Windows blocks its compiled extensions."""

from pathlib import Path

import sysconfig


def prefer_pure_python_sqlalchemy() -> None:
    """Use SQLAlchemy's Python modules instead of its blocked binaries.

    Windows application control refuses to load SQLAlchemy's compiled
    extensions. Each of those modules also ships as plain Python, but Python
    prefers the ``.pyd`` file and stops when that file is blocked. Moving the
    binaries aside lets the Python versions load.
    """
    root = Path(sysconfig.get_path("purelib")) / "sqlalchemy"
    if not root.is_dir():
        return
    for binary in root.rglob("*.pyd"):
        module_name = binary.name.split(".", 1)[0]
        if not binary.with_name(f"{module_name}.py").is_file():
            continue
        destination = binary.with_name(binary.name + ".blocked")
        if destination.exists():
            continue
        try:
            binary.rename(destination)
        except OSError:
            continue
