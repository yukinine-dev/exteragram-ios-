"""Verify the independently versioned message-time preference in a multi-setting bundle."""
import plistlib
import sys
from pathlib import Path

KEY = "etg.appearance.messageTime.showSeconds"

def verify_seconds(specifiers):
    if not isinstance(specifiers, list):
        raise ValueError("Invalid Settings.bundle specifiers")
    rows = [r for r in specifiers if isinstance(r, dict) and r.get("Key") == KEY]
    if len(rows) != 1 or rows[0].get("Type") != "PSToggleSwitchSpecifier" or rows[0].get("DefaultValue") is not False:
        raise ValueError("Expected exactly one message-time toggle with a boolean false default")

if __name__ == "__main__":
    verify_seconds(plistlib.loads(Path(sys.argv[1]).read_bytes())["PreferenceSpecifiers"])
