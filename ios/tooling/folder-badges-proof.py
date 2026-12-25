#!/usr/bin/env python3
"""Check the read-only folder badge overlay, not a simulator or UI test."""
import argparse
import json
import plistlib
import subprocess
from pathlib import Path

IOS = Path(__file__).resolve().parents[1]
FRAGMENT = IOS / "feature-slices/0005-folder-unread-badges"
NODE = Path("submodules/TelegramUI/Components/ChatList/ChatListFilterTabContainerNode")
SOURCE = NODE / "Sources/ChatListFilterTabContainerNode.swift"
KEY = "etg.appearance.chatFolders.hideUnreadBadges"


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def accessibility_block(source):
    start = source.index("        self.buttonNode.accessibilityLabel = title.text")
    end = source.index("        self.containerNode.isGestureEnabled", start)
    return source[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Patched, source-verified Telegram-iOS checkout")
    parser.add_argument("--integrated", action="store_true", help="Require the assembled native Settings bundle instead of checking the fragment")
    args = parser.parse_args()
    settings = FRAGMENT if not args.integrated else args.checkout / "submodules/ETGKit/Settings.bundle"
    entries = plistlib.loads((settings / "Root.plist").read_bytes())["PreferenceSpecifiers"]
    matches = [item for item in entries if item.get("Key") == KEY]
    require(len(matches) == 1, "Expected exactly one native folder-badge switch")
    switch = matches[0]
    require(switch["Type"] == "PSToggleSwitchSpecifier" and switch["DefaultValue"] is False, "The native switch must be off by default")
    require("ETG_CHAT_FOLDERS" in {item.get("Title") for item in entries if item.get("Type") == "PSGroupSpecifier"}, "Missing chat folders group")
    for language in ("en", "ru"):
        labels = json.loads((FRAGMENT / f"{language}.json").read_text())
        require(switch["Title"] in labels and "ETG_HIDE_FOLDER_BADGES_FOOTER" in labels, f"Incomplete {language} labels")
        if args.integrated:
            strings = (settings / f"{language}.lproj/Root.strings").read_text()
            for key, title in labels.items():
                expected = f'{json.dumps(key)} = {json.dumps(title, ensure_ascii=False)};'
                require(expected in strings, f"Native Settings bundle is missing {language} label {key}")
    require('"//submodules/ETGKit"' in (args.checkout / NODE / "BUILD").read_text(), "ETGKit is not a dependency of the actual folder-tab component")
    source = (args.checkout / SOURCE).read_text()
    original = subprocess.check_output(
        ["git", "-C", str(args.checkout), "show", f"HEAD:{SOURCE.as_posix()}"], text=True
    )
    require(accessibility_block(source) == accessibility_block(original), "The original VoiceOver semantics changed")
    for anchor in (
        "FolderBadgePreference().hidesBadges",
        "showsBadge(unreadCount: unreadCount, hidesBadges: hidesBadges)",
        "unreadCount: unreadCount, unreadHasUnmuted: unreadHasUnmuted, showsUnreadBadge: showsUnreadBadge",
        "isEditing || isDisabled || isReordering || !self.showsUnreadBadge",
        "if !self.showsUnreadBadge || self.isReordering || self.isEditing || self.isDisabled",
        "itemNode.showsUnreadBadge != showsUnreadBadge",
        "UIApplication.didBecomeActiveNotification",
    ):
        require(anchor in source, f"Missing folder-tab wiring: {anchor}")
    subprocess.run(["swiftc", "-frontend", "-parse", args.checkout / SOURCE], check=True)
    label = "assembled Settings bundle" if args.integrated else "Settings fragment (not yet assembled)"
    print(f"PASS: {label}; native switch contract, actual folder-tab source parse, unchanged VoiceOver block")


if __name__ == "__main__":
    main()
