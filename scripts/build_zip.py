#!/usr/bin/env python3
"""Build a clean, reproducible surveyorGIS QGIS plugin ZIP."""

from pathlib import Path
import shutil
import sys
import zipfile


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = REPO_ROOT / "sgis_plugin"
DIST_ROOT = REPO_ROOT / "dist"

EXCLUDED_DIR_NAMES = {
    "__pycache__",
    ".pytest_cache",
    "legacy",
    "tests",
    "sql",
    ".git",
    ".github",
    ".vs",
}

EXCLUDED_FILE_NAMES = {
    "Thumbs.db",
    "config.json",
}


def package_version() -> str:
    metadata = PACKAGE_ROOT / "metadata.txt"
    if not metadata.exists():
        raise RuntimeError("Missing sgis_plugin/metadata.txt")

    for line in metadata.read_text(encoding="utf-8").splitlines():
        if line.startswith("version="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("metadata.txt does not contain a version")


def should_include(path: Path) -> bool:
    relative = path.relative_to(PACKAGE_ROOT)
    if any(part in EXCLUDED_DIR_NAMES for part in relative.parts[:-1]):
        return False
    if path.name in EXCLUDED_FILE_NAMES:
        return False
    if path.suffix.lower() in {".pyc", ".pyo"}:
        return False
    return True


def build_zip() -> Path:
    if not PACKAGE_ROOT.is_dir():
        raise RuntimeError("Missing sgis_plugin package directory")

    DIST_ROOT.mkdir(parents=True, exist_ok=True)
    version = package_version()
    output = DIST_ROOT / f"sgis_plugin-{version}.zip"

    if output.exists():
        output.unlink()

    for stale_zip in DIST_ROOT.glob("sgis_plugin-*.zip"):
        if stale_zip != output:
            stale_zip.unlink()

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(PACKAGE_ROOT.rglob("*")):
            if path.is_file() and should_include(path):
                archive.write(path, Path("sgis_plugin") / path.relative_to(PACKAGE_ROOT))

    return output


def main() -> int:
    try:
        output = build_zip()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
