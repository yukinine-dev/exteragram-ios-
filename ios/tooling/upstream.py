#!/usr/bin/env python3
"""Materialize/check a pinned source slice, or apply ETG to a disposable detached checkout."""
from settings_contract import verify_bundle

import argparse
import json
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

IOS = Path(__file__).resolve().parents[1]
ROOT = IOS.parent
LOCK = json.loads((IOS / "provenance/source-manifest.json").read_text())
BASE = next(s for s in LOCK["sources"] if s["id"] == "telegram-ios")
PIN = BASE["commit"]
MASTER = BASE["repository"] + ".git"
NODE = "submodules/TelegramUI/Components/Chat/ChatMessageDateAndStatusNode"
SLICE = [".gitmodules", "README.md", "versions.json", "Telegram/BUILD",
         NODE + "/BUILD", NODE + "/Sources/StringForMessageTimestampStatus.swift",
         "submodules/TextFormat/Sources/DateFormat.swift",
         "submodules/TelegramCore/Sources/SyncCore/SyncCore_OutgoingScheduleInfoMessageAttribute.swift"]
# Native Settings entry points plus the unmodified model code used by the host proof.
PEER = "submodules/TelegramUI/Components/PeerInfo"
MODEL = "submodules/TelegramUI/Components/Settings/SettingsModel"
SLICE += ["submodules/SettingsUI/Sources/Data and Storage/DataAndStorageSettingsController.swift",
          PEER + "/PeerInfoScreen/Sources/PeerInfoScreen.swift",
          PEER + "/PeerInfoScreen/Sources/PeerInfoSettingsItems.swift",
          PEER + "/PeerInfoScreen/Sources/PeerInfoScreenSettingsActions.swift",
          PEER + "/ProfileScreen/Sources/Settings/SettingsActions.swift",
          PEER + "/ProfileScreen/Sources/Settings/SettingsRowViews.swift",
          MODEL + "/Sources/SettingsRows.swift", MODEL + "/Sources/SettingsSwitch.swift",
          MODEL + "/Tests/SettingsModelTests.swift"]
SLICE += [
    "submodules/TelegramUI/BUILD",
    "submodules/Display/Source/Font.swift",
    "submodules/TelegramUI/Sources/Chat/ChatControllerLoadDisplayNode.swift",
    "submodules/TelegramUI/Sources/ChatControllerNode.swift",
    "submodules/TelegramUI/Sources/ChatHistoryListNode.swift",
    "submodules/TelegramUI/Sources/MentionChatInputContextPanelNode.swift",
    "submodules/TelegramUI/Components/TabBarComponent/Sources/TabBarComponent.swift",
    "submodules/GalleryUI/BUILD",
    "submodules/GalleryUI/Sources/Items/UniversalVideoGalleryItem.swift",
    "submodules/MediaPickerUI/BUILD",
    "submodules/MediaPickerUI/Sources/MediaPickerScreen.swift",
    "submodules/TelegramUI/Components/ChatMediaSend/Sources/MediaPickerCameraCell.swift",
    "submodules/TelegramUI/Components/Chat/ChatEmptyNode/Sources/ChatEmptyNode.swift",
    "submodules/ChatListUI/BUILD",
    "submodules/ChatListUI/Sources/ChatListControllerNode.swift",
    "submodules/TelegramUI/Components/ChatList/ChatListV2Screen/BUILD",
    "submodules/TelegramUI/Components/ChatList/ChatListV2Screen/Sources/ChatListV2Screen.swift",
    "submodules/TelegramUI/Components/ChatList/ChatListV2Screen/Sources/ChatListV2ScreenFolders.swift",
    "submodules/TelegramUI/Sources/SharedAccountContext.swift",
    "submodules/TelegramUI/Components/HorizontalTabsComponent/Sources/HorizontalTabsComponent.swift",
    "submodules/TelegramUI/Components/ChatList/ChatListV2Screen/Sources/ChatListV2ScreenComponent.swift",
    "submodules/TelegramUI/Components/StorageUsageScreen/Sources/StorageKeepSizeComponent.swift",
    "submodules/TelegramUI/Components/StorageUsageScreen/Sources/StorageUsageScreen.swift"
]
FILES = [
    "BUILD",
    "Sources/ETGKit/MessageTimePreference.swift",
    "Sources/ETGKit/ComposerPreferences.swift",
    "Sources/ETGKit/MediaPresentationPreference.swift",
    "Sources/ETGKit/FolderBadgePreference.swift",
    "Settings.bundle/Root.plist",
    "Settings.bundle/en.lproj/Root.strings",
    "Settings.bundle/ru.lproj/Root.strings",
    "Settings.bundle/Media.plist",
    "Settings.bundle/en.lproj/Media.strings",
    "Settings.bundle/ru.lproj/Media.strings"
]
PATCHES = [IOS / "overlay" / name for name in [
    "0001-message-time-precision.patch",
    "0002-native-cache-controls.patch",
    "0003-composer-preferences.patch",
    "0004-navigation-labels.patch",
    "0005-folder-unread-badges.patch",
    "0006-media-presentation.patch",
    "0007-disable-greeting-sticker.patch",
    "0009-cache-limit-presets.patch",
    "0010-camera-font-compliance.patch"
]]

def git(path, *args, data=None):
    return subprocess.run(["git", "-C", str(path), *map(str, args)], input=data,
                          stdout=subprocess.PIPE, text=True, check=True).stdout.strip()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def boundary(path):
    require(path != ROOT and ROOT not in path.parents, "Choose a disposable directory outside the port repository.")
    require(path != Path("/") and path not in ROOT.parents, "Refusing an ancestor of the port repository.")

def check_link():
    require(re.fullmatch(r"[a-f0-9]{40}", PIN), "Non-immutable base pin")
    entry = git(ROOT, "ls-tree", "HEAD", "--", BASE["gitlink"])
    require(entry == f"160000 commit {PIN}\t{BASE['gitlink']}", "Outer repository gitlink and manifest disagree")
    url = git(ROOT, "config", "-f", ".gitmodules", "submodule.ios-telegram.url")
    path = git(ROOT, "config", "-f", ".gitmodules", "submodule.ios-telegram.path")
    require(url == MASTER == "https://github.com/TelegramMessenger/Telegram-iOS.git"
            and path == BASE["gitlink"], "Unexpected official upstream URL or path")

def fetch_slice(path):
    boundary(path)
    require(not path.exists(), "Destination must not exist; nothing will be replaced")
    path.mkdir()
    git(path, "init", "-q")
    git(path, "remote", "add", "origin", MASTER)
    git(path, "sparse-checkout", "init", "--no-cone")
    git(path, "sparse-checkout", "set", "--no-cone", "--stdin",
        data="".join("/" + p + "\n" for p in SLICE))
    git(path, "fetch", "--no-tags", "--depth=1", "--filter=blob:none", "origin", PIN)
    git(path, "-c", "submodule.recurse=false", "checkout", "--detach", "-q", "FETCH_HEAD")

def verify(path):
    require(path.is_dir() and Path(git(path, "rev-parse", "--show-toplevel")).resolve() == path,
            "Expected a distinct Telegram-iOS checkout")
    require(git(path, "rev-parse", "HEAD") == PIN and git(path, "rev-parse", "HEAD^{tree}") == BASE["tree"],
            "Unexpected upstream commit or tree")
    require(not git(path, "status", "--porcelain", "--untracked-files=normal"), "Upstream checkout is not clean")
    for p, sha in [("README.md", BASE["readme_blob"]), (".gitmodules", BASE["gitmodules_blob"])]:
        require(git(path, "rev-parse", f"HEAD:{p}") == sha, f"Unexpected upstream {p}")
    direct = {e["path"]:e["commit"] for e in BASE["direct_gitlinks"]}
    tree = git(path, "ls-tree", "-r", "HEAD").splitlines()
    actual = {l.split("\t", 1)[1]:l.split()[2] for l in tree if l.startswith("160000 commit ")}
    require(actual == direct, "Direct upstream gitlinks differ from manifest")
    config = json.loads((path / "versions.json").read_text())
    require(config["app"] == "13.5" and config["xcode"] == "27.1" and config["bazel"].split(":")[0] == "9.2.0",
            "Upstream version inputs differ")
    verify_bundle(IOS / "ETGKit/Settings.bundle/Root.plist")
    git(path, "apply", "--check", *PATCHES)
    print(f"PASS: release-13.5 {PIN}; {len(direct)} direct gitlinks; Settings contract; patch applies", flush=True)

def apply(path):
    boundary(path)
    require(subprocess.run(["git", "-C", str(path), "symbolic-ref", "-q", "HEAD"],
                           stdout=subprocess.DEVNULL).returncode == 1, "Detached checkout required")
    target = path / "submodules/ETGKit"
    require(not target.exists() and not target.is_symlink(), "ETG module already exists")
    for name in FILES:
        require((IOS / "ETGKit" / name).is_file(), f"Missing overlay source {name}")
    git(path, "apply", *PATCHES)
    for name in FILES:
        dst = target / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(IOS / "ETGKit" / name, dst)
    print("PASS: localized Settings bundle and ETGKit overlaid in disposable checkout only", flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["fetch-slice", "verify", "apply"])
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    check_link()
    path = args.checkout.resolve()
    if args.command == "fetch-slice":
        fetch_slice(path)
    verify(path)
    if args.command == "apply":
        apply(path)

if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as e:
        print("STOP:", e, file=sys.stderr)
        sys.exit(1)
