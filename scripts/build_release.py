from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from sublime_mcp_server import PACKAGE_DESCRIPTION, PACKAGE_DISPLAY_NAME, PACKAGE_VERSION  # noqa: E402


OUTPUT_NAME = f"{PACKAGE_DISPLAY_NAME}.sublime-package"
OUTPUT_PATH = REPO_ROOT / "dist" / OUTPUT_NAME


def iter_package_files() -> list[tuple[Path, str]]:
    files: list[tuple[Path, str]] = [
        (REPO_ROOT / ".python-version", ".python-version"),
        (REPO_ROOT / "LICENSE", "LICENSE"),
        (REPO_ROOT / "Main.sublime-menu", "Main.sublime-menu"),
        (REPO_ROOT / "MCPServer.sublime-commands", "MCPServer.sublime-commands"),
        (REPO_ROOT / "MCPServer.sublime-settings", "MCPServer.sublime-settings"),
        (REPO_ROOT / "messages.json", "messages.json"),
        (REPO_ROOT / "sublime_mcp_server_plugin.py", "sublime_mcp_server_plugin.py"),
    ]

    for path in sorted((REPO_ROOT / "messages").rglob("*")):
        if path.is_file():
            files.append((path, path.relative_to(REPO_ROOT).as_posix()))

    for path in sorted((REPO_ROOT / "sublime_mcp_server").rglob("*")):
        if not path.is_file():
            continue
        if path.suffix == ".pyc" or "__pycache__" in path.parts:
            continue
        files.append((path, path.relative_to(REPO_ROOT).as_posix()))

    return files


def package_metadata() -> dict[str, object]:
    return {
        "name": PACKAGE_DISPLAY_NAME,
        "version": PACKAGE_VERSION,
        "description": PACKAGE_DESCRIPTION,
        "platforms": ["*"],
        "sublime_text": ">=4171",
        "url": "https://github.com/benyue1978/sublime-mcp",
    }


def build() -> Path:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT_PATH, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for source_path, archive_path in iter_package_files():
            archive.write(source_path, archive_path)
        archive.writestr(
            "package-metadata.json",
            json.dumps(package_metadata(), ensure_ascii=False, indent=2) + "\n",
        )
    return OUTPUT_PATH


if __name__ == "__main__":
    print(build())
