#!/usr/bin/env python3
"""Check patch against the pinned source; optionally compile its real preference function."""
import argparse, hashlib, subprocess, tempfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("upstream", type=Path, help="directory containing the pinned component source")
p.add_argument("--static-only", action="store_true", help="skip the Swift preference execution")
a = p.parse_args()
root = Path(__file__).resolve().parents[2]
relative = Path("submodules/TelegramUI/Components/TabBarComponent/Sources/TabBarComponent.swift")
source = a.upstream / relative
data = source.read_bytes()
header = b"blob " + str(len(data)).encode() + b"\0"
assert hashlib.sha1(header + data).hexdigest() == "82ac96d6ab884aba8750278557219f0ec101d3d6", "wrong upstream blob"
with tempfile.TemporaryDirectory() as temp:
    temp = Path(temp)
    target = temp / relative
    target.parent.mkdir(parents=True)
    target.write_bytes(data)
    patch = root / "ios/overlay/0004-navigation-labels.patch"
    subprocess.run(["git", "apply", "--check", str(patch)], cwd=temp, check=True)
    subprocess.run(["git", "apply", str(patch)], cwd=temp, check=True)
    s = target.read_text()
    assert s.count("showsTitle: !component.isCompact && !etgHideNavigationBarLabels(),") == 2
    assert "showsTitle: true," in s  # width measurement remains upstream's
    assert "element.accessibilityLabel = item.accessibilityLabel" in s
    start = s.index("func etgHideNavigationBarLabels(")
    end = s.index("\n/// The items VoiceOver", start)
    if not a.static_only:
        fixture = '''import Foundation
import CoreFoundation
''' + s[start:end] + '''
let name = "etg.tests." + UUID().uuidString
let d = UserDefaults(suiteName: name)!
defer { d.removePersistentDomain(forName: name) }
let key = "etg.appearance.hideNavigationBarLabels"
precondition(!etgHideNavigationBarLabels(defaults: d))
d.set(true, forKey: key)
precondition(etgHideNavigationBarLabels(defaults: d))
d.set(false, forKey: key)
precondition(!etgHideNavigationBarLabels(defaults: d))
d.set("YES", forKey: key)
precondition(!etgHideNavigationBarLabels(defaults: d))
d.set(1, forKey: key)
precondition(!etgHideNavigationBarLabels(defaults: d))
d.removeObject(forKey: key)
precondition(!etgHideNavigationBarLabels(defaults: d))
print("PASS: missing/true/false/string/integer/reset")
'''
        f = temp / "main.swift"
        f.write_text(fixture)
        subprocess.run(["swiftc", str(f), "-o", str(temp / "proof")], check=True)
        subprocess.run([str(temp / "proof")], check=True)
print("PASS: pinned blob, patch applies, both rendering call sites, measurement and VoiceOver label retained")
