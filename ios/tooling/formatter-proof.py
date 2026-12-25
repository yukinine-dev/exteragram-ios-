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
start = callsite.index("    let showsSeconds = MessageTimePreference().showsSeconds")
end = callsite.index("    if let repeatPeriod = ", start)
render_block = callsite[start:end]
assert callsite.count("etgMessageTime(") == 6, "Expected definition and five real render call sites"
assert "value != scheduleWhenOnlineTimestamp" in render_block, "Sentinel must never gain seconds"
sentinel_source = checkout / "submodules/TelegramCore/Sources/SyncCore/SyncCore_OutgoingScheduleInfoMessageAttribute.swift"
sentinel, = [l for l in sentinel_source.read_text().splitlines() if l.startswith("public let scheduleWhenOnlineTimestamp:")]
preamble = """import Foundation
public enum FixtureClock { case regular, military }
public struct PresentationDateTimeFormat { public let timeFormat: FixtureClock }
"""
# Compile the actual patched expression, not a second hand-written version.
fixture = """
func check(_ secondPrecision: Bool, _ timestamp: Int32, _ clock: FixtureClock, _ expected: String) {
    MessageTimePreference().setShowsSeconds(secondPrecision)
    let dateTimeFormat = PresentationDateTimeFormat(timeFormat: clock)
""" + render_block + """
    precondition(dateText == expected, "Unexpected timestamp: " + dateText)
}
check(false, 47107, .military, "13:05")
check(true, 47107, .military, "13:05:07")
check(false, 47107, .regular, "1:05\\u{00a0}PM")
check(true, 47107, .regular, "1:05:07\\u{00a0}PM")
check(true, 0, .regular, "12:00:00\\u{00a0}AM")
check(true, 43200, .regular, "12:00:00\\u{00a0}PM")
check(false, scheduleWhenOnlineTimestamp, .military, "         ")
check(true, scheduleWhenOnlineTimestamp, .military, "         ")
MessageTimePreference().reset()
print("PASS: 8 synthetic upstream formatter/renderer cases (UTC; 12h/24h; schedule-when-online)")
"""
with tempfile.TemporaryDirectory(prefix="etg-formatter-") as tmp:
    path = Path(tmp)
    (path / "main.swift").write_text(preamble + sentinel + "\n" + functions + fixture)
    exe = path / "proof"
    subprocess.run(["swiftc", "-module-cache-path", str(path / "cache"),
                    str(checkout / "submodules/ETGKit/Sources/ETGKit/MessageTimePreference.swift"),
                    str(path / "main.swift"), "-o", str(exe)], check=True)
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, TZ="UTC", LC_ALL="C")
    subprocess.run([str(exe)], env=env, check=True)
