#!/usr/bin/env python3
"""Compile the two unmodified upstream formatting functions with a type-only fixture.
This is a scoped contract test, not a build of Telegram's complete Bazel target.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ios = Path(__file__).resolve().parents[1]
checkout = Path(sys.argv[1]).resolve()
source = (checkout / "submodules/TextFormat/Sources/DateFormat.swift").read_text()
start = source.index("public func stringForShortTimestamp(")
end = source.index("\npublic func stringForShortDate(", start)
functions = source[start:end]
assert functions.count("public func ") == 2, "Unreviewed upstream API change"
callsite = (checkout / "submodules/TelegramUI/Components/Chat/ChatMessageDateAndStatusNode/Sources/StringForMessageTimestampStatus.swift").read_text()
anchor = "var dateText = "
calls = [l.strip().removeprefix(anchor) for l in callsite.splitlines() if l.strip().startswith(anchor)]
reads = [l.strip() for l in callsite.splitlines() if l.strip().startswith("let showsSeconds = ")]
assert reads == ["let showsSeconds = MessageTimePreference().showsSeconds"], "Missing real preference read"
assert len(calls) == 1 and callsite.count("withSeconds: showsSeconds)") == 5, "Incomplete renderer coverage"
preamble = """import Foundation
public enum FixtureClock { case regular, military }
public struct PresentationDateTimeFormat { public let timeFormat: FixtureClock }
"""
# Compile the actual patched expression, not a second hand-written version.
fixture = """
func check(_ secondPrecision: Bool, _ timestamp: Int32, _ clock: FixtureClock, _ expected: String) {
    MessageTimePreference().setShowsSeconds(secondPrecision)
    let dateTimeFormat = PresentationDateTimeFormat(timeFormat: clock)
    """ + reads[0] + """
    let actual = """ + calls[0] + """
    precondition(actual == expected, "Unexpected timestamp: " + actual)
}
check(false, 47107, .military, "13:05")
check(true, 47107, .military, "13:05:07")
check(false, 47107, .regular, "1:05\\u{00a0}PM")
check(true, 47107, .regular, "1:05:07\\u{00a0}PM")
check(true, 0, .regular, "12:00:00\\u{00a0}AM")
check(true, 43200, .regular, "12:00:00\\u{00a0}PM")
MessageTimePreference().reset()
print("PASS: 6 synthetic upstream formatter/call-site cases (UTC; 12h/24h)")
"""
with tempfile.TemporaryDirectory(prefix="etg-formatter-") as tmp:
    path = Path(tmp)
    (path / "main.swift").write_text(preamble + functions + fixture)
    exe = path / "proof"
    subprocess.run(["swiftc", "-module-cache-path", str(path / "cache"),
                    str(checkout / "submodules/ETGKit/Sources/ETGKit/MessageTimePreference.swift"),
                    str(path / "main.swift"), "-o", str(exe)], check=True)
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, TZ="UTC", LC_ALL="C")
    subprocess.run([str(exe)], env=env, check=True)
