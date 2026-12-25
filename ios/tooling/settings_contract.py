"""Verify the independently versioned message-time preference in a multi-setting bundle."""
import plistlib
import re
import sys
from pathlib import Path

KEY = "etg.appearance.messageTime.showSeconds"

def verify_seconds(specifiers):
    if not isinstance(specifiers, list):
        raise ValueError("Invalid Settings.bundle specifiers")
    rows = [r for r in specifiers if isinstance(r, dict) and r.get("Key") == KEY]
    if len(rows) != 1 or rows[0].get("Type") != "PSToggleSwitchSpecifier" or rows[0].get("DefaultValue") is not False:
        raise ValueError("Expected exactly one message-time toggle with a boolean false default")

ROOT_TOGGLES = {
    KEY: "ETG_SECONDS",
    "etg.appearance.hideNavigationBarLabels": "ETG_HIDE_TAB_LABELS",
    "etg.appearance.disableGreetingSticker": "ETG_DISABLE_GREETING_STICKER",
    "etg.chats.composer.hideKeyboardOnScroll": "ETGHideKeyboardOnScroll",
    "etg.chats.composer.addCommaAfterMention": "ETGAddCommaAfterMention",
    "etg.appearance.chatFolders.hideUnreadBadges": "ETG_HIDE_FOLDER_BADGES",
}
MEDIA_CAMERA = "etg.media.attachment.hideCameraTile"
MEDIA_SEEK = "etg.media.gallery.doubleTapSeek"

def dict_strings(path):
    data = path.read_bytes()
    try:
        result = plistlib.loads(data)
    except plistlib.InvalidFileException:
        enc = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        items = re.findall(r'^\s*"([^"]+)"\s*=\s*"((?:[^"\\]|\\.)+)";\s*$', data.decode(enc), re.M)
        if len(items) != len(dict(items)):
            raise ValueError(f"Duplicate localization key in {path}")
        result = dict(items)
    if not isinstance(result, dict):
        raise ValueError(f"Invalid localization: {path}")
    return result

def verify_pane(path, expected, child=None):
    pane = plistlib.loads(path.read_bytes())
    specs = pane["PreferenceSpecifiers"]
    assert pane["StringsTable"] == path.stem
    keys = [r["Key"] for r in specs if "Key" in r]
    if len(keys) != len(set(keys)) or set(keys) != set(expected):
        raise ValueError(f"Missing, extra, or duplicate preference keys in {path}")
    for r in specs:
        if "Key" in r:
            key = r["Key"]
            typ, default, title = expected[key]
            if r.get("Type") != typ or r.get("Title") != title or type(r.get("DefaultValue")) is not type(default) or r.get("DefaultValue") != default:
                raise ValueError(f"Invalid preference contract: {key}")
            if key == MEDIA_SEEK and (r.get("Values") != ["5","10","15","30"] or r.get("Titles") != ["ETG_MEDIA_5S","ETG_MEDIA_10S","ETG_MEDIA_15S","ETG_MEDIA_30S"]):
                raise ValueError("Invalid media interval choices")
    panes = [(r.get("File"),r.get("Title")) for r in specs if r.get("Type") == "PSChildPaneSpecifier"]
    if panes != ([child] if child else []):
        raise ValueError(f"Unexpected child pane registration: {path}")
    required = {r[k] for r in specs for k in ("Title","FooterText") if k in r}
    required.update(x for r in specs for x in r.get("Titles", []))
    for lang in ("en", "ru"):
        localization = dict_strings(path.parent / f"{lang}.lproj/{path.stem}.strings")
        if not required <= set(localization) or any(not isinstance(localization[key], str) or not localization[key].strip() for key in required):
            raise ValueError(f"Missing localization in {lang}/{path.stem}")

def verify_bundle(root):
    root = Path(root)
    toggle = "PSToggleSwitchSpecifier"
    verify_pane(root, {k: (toggle,False,v) for k,v in ROOT_TOGGLES.items()}, child=("Media","ETG_MEDIA_SETTINGS"))
    verify_pane(root.parent / "Media.plist", {MEDIA_CAMERA:(toggle,False,"ETG_MEDIA_HIDE_CAMERA"), MEDIA_SEEK:("PSMultiValueSpecifier","15","ETG_MEDIA_SEEK")})
    print("PASS: Settings.bundle exact unique keys/defaults, reachable media child pane and EN/RU localizations")

if __name__ == "__main__":
    verify_bundle(Path(sys.argv[1]))
