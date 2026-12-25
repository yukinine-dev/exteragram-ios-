#!/usr/bin/env python3
"""Verify the exact pinned renderer patch; execute the actual preference function."""
import argparse, hashlib, subprocess, tempfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("upstream", type=Path, help="directory containing the pinned component source")
p.add_argument("--static-only", action="store_true")
a = p.parse_args()
root = Path(__file__).resolve().parents[2]
relative = Path("submodules/TelegramUI/Components/Chat/ChatEmptyNode/Sources/ChatEmptyNode.swift")
data = (a.upstream / relative).read_bytes()
header = b"blob " + str(len(data)).encode() + b"\0"
assert hashlib.sha1(header + data).hexdigest() == "ac7f54bb5b27e3e1cc6cdcfd22fc35ad35912eae", "wrong upstream blob"
with tempfile.TemporaryDirectory() as temp:
    temp = Path(temp)
    target = temp / relative
    target.parent.mkdir(parents=True)
    target.write_bytes(data)
    patch = root / "ios/overlay/0007-disable-greeting-sticker.patch"
    subprocess.run(["git", "apply", "--check", str(patch)], cwd=temp, check=True)
    subprocess.run(["git", "apply", str(patch)], cwd=temp, check=True)
    s = target.read_text()
    start = s.index("                            contentType = etgHideDefaultGreetingSticker(")
    assert s.count("etgHideDefaultGreetingSticker(") == 2  # helper plus sole renderer use
    assert "contentType = .starsRequired(sendPaidMessageStars.value)" in s
    assert "contentType = .premiumRequired" in s
    assert "if case .customGreeting = emptyType {\n                contentType = .greeting" in s
    assert "if interfaceState.businessIntro != nil {\n                                displayAttachedDescription = true" in s[start:]
    assert "case .regular:\n                node = ChatEmptyNodeRegularChatContent()" in s
    assert "text = interfaceState.strings.Conversation_EmptyPlaceholder" in s
    if not a.static_only:
        helper_start = s.index("private func etgHideDefaultGreetingSticker(")
        helper_end = s.index("\nprivate protocol ChatEmptyNodeContent", helper_start)
        fixture = '''import Foundation
import CoreFoundation
''' + s[helper_start:helper_end] + '''
let name = "etg.tests." + UUID().uuidString
let d = UserDefaults(suiteName: name)!
defer { d.removePersistentDomain(forName: name) }
let key = "etg.appearance.disableGreetingSticker"
func hidden(_ business: Bool) -> Bool {
    etgHideDefaultGreetingSticker(hasBusinessIntro: business, defaults: d)
}
precondition(!hidden(false))
precondition(!hidden(true))
d.set(true, forKey: key)
precondition(hidden(false))
precondition(!hidden(true))
d.set(false, forKey: key)
precondition(!hidden(false))
precondition(!hidden(true))
d.set("YES", forKey: key)
precondition(!hidden(false))
d.set(1, forKey: key)
precondition(!hidden(false))
d.removeObject(forKey: key)
precondition(!hidden(false))
print("PASS: missing/true/false/string/integer/reset; business intro unchanged")
'''
        f = temp / "main.swift"
        f.write_text(fixture)
        subprocess.run(["swiftc", str(f), "-o", str(temp / "proof")], check=True)
        subprocess.run([str(temp / "proof")], check=True)
print("PASS: pinned blob; renderer patch applies; regular placeholder, custom greeting, business intro and messaging-required states retained")
