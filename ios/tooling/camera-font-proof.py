#!/usr/bin/env python3
"""Check that the two known Apple-designed camera font copies are not selected or packaged."""
import hashlib
import plistlib
import re
import sys
from pathlib import Path

FONTS = {
    "AremacFS-Regular.otf": (44204, "bb02badf76a10bf9b404c9f8e40f1edba5bd40c2"),
    "AremacFS-Semibold.otf": (44468, "ae36bb6c9f9fce1c9bea55a20869ced4a5f096f7"),
}
NAMES = {name.casefold() for name in FONTS}
SIZES = {size for size, _ in FONTS.values()}
HASHES = {sha for _, sha in FONTS.values()}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_source(root):
    resources = (root / "submodules/TelegramUI/BUILD").read_text()
    m = re.search(r'name = "TelegramUIResources",.*?\], exclude = \[(.*?)\]\),', resources, re.S)
    require(m is not None, "TelegramUIResources exclusions missing")
    for name in FONTS:
        require(f'"Resources/Fonts/{name}"' in m.group(1), f"Missing resource exclusion: {name}")
    main = (root / "Telegram/BUILD").read_text()
    require(not any(name in main for name in FONTS), "Old camera font still registered")
    font = (root / "submodules/Display/Source/Font.swift").read_text()
    require(bool(re.search(r'case \.camera:\s*(?://[^\n]*\n\s*)?font = UIFont\.systemFont\(ofSize: size, weight: weight\.weight\)', font)),
            "Camera design must use the public system font API")
    require("encodeText" not in font and 'UIFont.systemFont(ofSize: size, weight: weight.weight)' in font,
            "Old encoded camera font lookup still present")


def verify_product(app):
    info = plistlib.loads((app / "Info.plist").read_bytes())
    registered = info.get("UIAppFonts", [])
    require(isinstance(registered, list), "Unexpected UIAppFonts type")
    for entry in registered:
        require(isinstance(entry, str) and Path(entry).name.casefold() not in NAMES,
                "Old camera font registered in app")
    for path in app.rglob("*"):
        require(path.name.casefold() not in NAMES, f"Old camera font copied into app: {path.name}")
        if path.is_file() and not path.is_symlink() and path.stat().st_size in SIZES:
            data = path.read_bytes()
            # Compare the exact Git blob identity, also detecting a renamed copy.
            blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
            require(hashlib.sha1(blob, usedforsecurity=False).hexdigest() not in HASHES,
                    f"Known Apple camera font copied into app: {path.name}")


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 3 and sys.argv[1] in ("source", "product"),
                "Usage: camera-font-proof.py source|product PATH")
        if sys.argv[1] == "source":
            verify_source(Path(sys.argv[2]))
        else:
            verify_product(Path(sys.argv[2]))
    except (ValueError, OSError, plistlib.InvalidFileException) as error:
        print(f"STOP: camera font compliance: {error}", file=sys.stderr)
        sys.exit(1)
    print(f"PASS: {sys.argv[1]} excludes the two known Apple camera font copies")
