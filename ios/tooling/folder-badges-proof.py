#!/usr/bin/env python3
"""Prove the Settings and two native folder-tab mapping contracts, not UIKit."""
import argparse
import json
import plistlib
import re
import subprocess
import tempfile
from pathlib import Path

IOS = Path(__file__).resolve().parents[1]
FRAGMENT = IOS / "feature-slices/0005-folder-unread-badges"
LEGACY = Path("submodules/ChatListUI")
V2 = Path("submodules/TelegramUI/Components/ChatList/ChatListV2Screen")
TABS = Path("submodules/TelegramUI/Components/HorizontalTabsComponent/Sources/HorizontalTabsComponent.swift")
FACTORY = Path("submodules/TelegramUI/Sources/SharedAccountContext.swift")
KEY = "etg.appearance.chatFolders.hideUnreadBadges"
PREFERENCE = Path("Sources/ETGKit/FolderBadgePreference.swift")


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def mapping_fragment(source):
    start = source.index("if FolderBadgePreference.showsBadge(unreadCount: unread.value, hidesBadges: hidesBadges)")
    block = re.match(
        r"if FolderBadgePreference\.showsBadge[^\n]+\n.*?\n[ \t]*\}"
        r"\n[ \t]*if unread\.value != 0 \{\n[ \t]*accessibilityValue = [^\n]+\n[ \t]*\}",
        source[start:], re.DOTALL,
    )
    require(block is not None, "Visual badge and announced count must be independent")
    return block.group(0)


def execute_production_mappings(legacy, v2, preference):
    fixture = """
struct Fixtures {
    func renderLegacy(_ unread: FixtureUnread, _ hidesBadges: Bool) -> Result {
        var badge: HorizontalTabsComponent.Tab.Badge?
        var accessibilityValue: String?
        %s
        return (badge, accessibilityValue)
    }

    func renderV2(_ unread: FixtureUnread, _ hidesBadges: Bool) -> Result {
        let presentationData = self.presentationData
        var badge: HorizontalTabsComponent.Tab.Badge?
        var accessibilityValue: String?
        %s
        return (badge, accessibilityValue)
    }

    typealias Result = (HorizontalTabsComponent.Tab.Badge?, String?)
    let presentationData = FixturePresentation()
}

struct FixtureUnread { let value: Int; let hasUnmuted: Bool }
struct FixturePresentation { let strings = FixtureStrings() }
struct FixtureStrings {
    func VoiceOver_Chat_UnreadMessages(_ count: Int32) -> String { "unread: \\(count)" }
}
enum HorizontalTabsComponent {
    enum Tab {
        struct Badge { let title: String; let isAccent: Bool }
    }
}

let fixture = Fixtures()
for render in [fixture.renderLegacy, fixture.renderV2] {
    for count in [0, 1, 267, Int.max] {
        for hasUnmuted in [false, true] {
            for hidesBadges in [false, true] {
                let (badge, accessibility) = render(.init(value: count, hasUnmuted: hasUnmuted), hidesBadges)
                if count == 0 || hidesBadges {
                    precondition(badge == nil)
                } else {
                    precondition(badge?.title == String(count) && badge?.isAccent == hasUnmuted)
                }
                precondition(accessibility == (count == 0 ? nil : "unread: \\(Int32(clamping: count))"))
            }
        }
    }
}
""" % (mapping_fragment(legacy), mapping_fragment(v2))
    with tempfile.TemporaryDirectory(prefix="etg-folder-badge-proof-") as directory:
        source = Path(directory) / "main.swift"
        source.write_text(fixture)
        executable = Path(directory) / "folder-badge-mappings"
        subprocess.run(["swiftc", source, preference, "-o", executable], check=True)
        subprocess.run([executable], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Patched, source-verified Telegram-iOS checkout")
    parser.add_argument("--integrated", action="store_true", help="Require the assembled native Settings bundle instead of checking the fragment")
    args = parser.parse_args()
    kit = args.checkout / "submodules/ETGKit" if args.integrated else IOS / "ETGKit"
    settings = kit / "Settings.bundle" if args.integrated else FRAGMENT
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

    legacy_file = args.checkout / LEGACY / "Sources/ChatListControllerNode.swift"
    v2_file = args.checkout / V2 / "Sources/ChatListV2ScreenFolders.swift"
    legacy, v2 = legacy_file.read_text(), v2_file.read_text()
    factory = (args.checkout / FACTORY).read_text()
    require("return ChatListV2Screen(context:" in factory and "return ChatListControllerImpl(context:" in factory, "The upstream controller factory no longer uses both list implementations")
    v2_controller = args.checkout / V2 / "Sources/ChatListV2Screen.swift"
    v2_component = args.checkout / V2 / "Sources/ChatListV2ScreenComponent.swift"
    require(".headerPanels(isTablet:" in v2_component.read_text(), "Missing V2 header entry point")
    require("UIApplication.didBecomeActiveNotification" in v2_controller.read_text() and "self.shared.onFoldersUpdated?(.immediate)" in v2, "Missing V2 foreground refresh")
    require("UIApplication.didBecomeActiveNotification" in legacy and "self.requestNavigationBarLayout(transition: .immediate)" in legacy, "Missing legacy foreground refresh")
    require("element.accessibilityValue = tab.accessibilityValue ?? tab.badge?.title" in (args.checkout / TABS).read_text(), "The tabs no longer expose the independent accessibility value")
    for path in (LEGACY, V2):
        require('"//submodules/ETGKit"' in (args.checkout / path / "BUILD").read_text(), f"Missing Bazel dependency in {path}")
    for source in (legacy, v2):
        require("accessibilityValue: accessibilityValue" in source and "badge: badge" in source, "The folder tab does not get the badge and accessibility values separately")
        all_tab = re.search(r"case \.all:\n[^\n]+\n[^\n]+\n[^\n]+\n[ \t]*case let \.filter\(idValue", source)
        require(all_tab is not None and "badge" not in all_tab.group(0), "All Chats must not gain a badge")
    subprocess.run(["swiftc", "-frontend", "-parse", legacy_file, v2_file, v2_controller], check=True)
    execute_production_mappings(legacy, v2, kit / PREFERENCE)
    label = "assembled Settings bundle" if args.integrated else "Settings fragment (not yet assembled)"
    print(f"PASS: {label}; native source parse; 32 production mapping cases, including independent VoiceOver counts and badge accents")


if __name__ == "__main__":
    main()
