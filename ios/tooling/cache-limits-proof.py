#!/usr/bin/env python3
"""Prove the cache menu's policy and tap callback from a patched Telegram 13.5 checkout."""
import subprocess
import sys
import tempfile
from pathlib import Path

src = Path(sys.argv[1]).resolve() / "submodules/TelegramUI/Components/StorageUsageScreen/Sources"
picker = src / "StorageKeepSizeComponent.swift"
screen = src / "StorageUsageScreen.swift"
code = picker.read_text()


def section(start, end):
    return code[code.index(start):code.index(end, code.index(start))]


def check(value, msg):
    if not value:
        raise SystemExit("FAIL: " + msg)


check("value: cacheSettings?.defaultCacheStorageLimitGigabytes," in screen.read_text(), "invented loading value")
check("let value = max(5, value)" in screen.read_text() and
      "current.defaultCacheStorageLimitGigabytes = value" in screen.read_text(), "native writer contract")
for fragment in ["self.button.showsMenuAsPrimaryAction = true", "self.button.isEnabled = current != nil",
                 "attributes: value < 5 ? .disabled : []", "state: value == current ? .on : .off",
                 "self.button.accessibilityValue = title", "self.currentComponent = component"]:
    check(fragment in code, "native menu contract: " + fragment)

# Host run: compile the real selection policy, formatter branches, and UIAction body rather
# than a separately reimplemented model. Stub only UIKit-adjacent data and presentation.
with tempfile.TemporaryDirectory(prefix="etg-limit-proof-") as tmp:
    path = Path(tmp)
    (path / "main.swift").write_text("""
import Foundation
private struct PresentationStrings { let Cache_NoLimit = "UNLIMITED" }
private struct DataSizeStringFormatting { init(strings: PresentationStrings, decimalSeparator: String) {} }
private func dataSizeString(_ bytes: Int64, formatting: DataSizeStringFormatting) -> String { String(bytes) }
""" + section("private func stringForCacheSize", "private func totalDiskSpace") +
        section("private func etgCacheLimitChoices", "private let cacheLimitDeviceCapacity") + """
private final class Fixture {
    let value: Int32?
    var writes: [Int32] = []
    init(_ initial: Int32?) { value = initial }
    func updateValue(_ value: Int32) { writes.append(value) }
}
private final class Menu {
    var currentComponent: Fixture?
    func prepare(_ component: Fixture, choice value: Int32) -> () -> Void {
        currentComponent = component
        return { [weak self, weak component] in
""" + section("                    guard let component, self?.currentComponent", "                }\n            }\n            self.button.menu") + """
        }
    }
}
private func prove() {
    let g: Int64 = 1024 * 1024 * 1024
    let u = Int32.max
    for (bytes, expected): (Int64, [Int32]) in [
        (0, [5, 8, u]), (16*g, [5, 8, u]), (16*g+1, [5, 8, 16, u]),
        (32*g, [5, 8, 16, u]), (32*g+1, [5, 8, 16, 32, u]),
        (50*g, [5, 8, 16, 32, u]), (50*g+1, [5, 16, 32, u]),
        (100*g, [5, 16, 32, u]), (100*g+1, [5, 16, 20, 32, 50, u]),
        (Int64.max, [5, 16, 20, 32, 50, u])
    ] {
        precondition(etgCacheLimitChoices(bytes: bytes, current: nil) == expected)
    }
    precondition(etgCacheLimitChoices(bytes: 128*g, current: 4).first == 4)
    precondition(etgCacheLimitChoices(bytes: 128*g, current: 20) == [5,16,20,32,50,u])
    precondition(etgCacheLimitChoices(bytes: 128*g, current: 101) == [5,16,20,32,50,101,u])
    precondition(etgCacheLimitChoices(bytes: 128*g, current: -1).first == 5)
    let strings = PresentationStrings()
    precondition(stringForCacheSize(strings: strings, size: u) == "UNLIMITED")
    precondition(stringForCacheSize(strings: strings, size: 101) == String(Int64(101)*g))
    let selected = Fixture(20), updated = Fixture(32), loading = Fixture(nil)
    let menu = Menu()
    let first = menu.prepare(selected, choice: 16)
    precondition(selected.writes.isEmpty) // opening never changes the setting
    first()
    precondition(selected.writes == [16])
    menu.prepare(selected, choice: 20)()  // already selected
    menu.prepare(selected, choice: 4)()   // invalid native choice
    menu.prepare(loading, choice: 32)()   // loading
    first()                              // another component now owns the view
    precondition(selected.writes == [16] && loading.writes.isEmpty)
    menu.prepare(updated, choice: u)()
    precondition(updated.writes == [u])
    print("PASS: capacity boundaries, stored/legacy values, unlimited, loading, no implicit writes, active/stale menu actions")
}
prove()
""")
    subprocess.run(["swiftc", "-frontend", "-parse", str(screen), str(picker)], check=True)
    subprocess.run(["swiftc", str(path / "main.swift"), "-o", str(path / "proof")], check=True)
    subprocess.run([str(path / "proof")], check=True)
