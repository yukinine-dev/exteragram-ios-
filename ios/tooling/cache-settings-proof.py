#!/usr/bin/env python3
"""Check all routes, parse the actual overlaid files and execute the pinned Settings model tests."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

src = Path(sys.argv[1]).resolve() / "submodules"
peer = src / "TelegramUI/Components/PeerInfo"
model = src / "TelegramUI/Components/Settings/SettingsModel"
classic = peer / "PeerInfoScreen/Sources"
modern = peer / "ProfileScreen/Sources/Settings"
data = src / "SettingsUI/Sources/Data and Storage/DataAndStorageSettingsController.swift"


def expect(condition, message):
    if not condition:
        raise SystemExit("FAIL: " + message)


def contains(path, fragment):
    expect(fragment in path.read_text(), str(path) + ": route does not match")


# Opening a shortcut must only navigate to the real, active-account manager. Reading this
# source contract doesn't simulate touching a row or exercising the storage engine.
classicRows = (classic / "PeerInfoSettingsItems.swift").read_text()
classicIds = re.findall(r"items\[\.advanced\]!.append\(PeerInfoScreenDisclosureItem\(id: (\d+)", classicRows)
expect(len(classicIds) == len(set(classicIds)), "duplicate classic Settings row id")
contains(classic / "PeerInfoSettingsItems.swift", """text: presentationData.strings.ChatSettings_Cache, icon: PresentationResourcesSettings.storageUsage, action: {
        interaction.openSettings(.storageUsage)
    }))""")
contains(classic / "PeerInfoScreenSettingsActions.swift", """case .storageUsage:
            push(etgStorageUsageController(context: self.context))""")
contains(modern / "SettingsRowViews.swift", """case .storageUsage:
                    cardRows.append(disclosure("storageUsage", icon: PresentationResourcesSettings.storageUsage, title: strings.ChatSettings_Cache, destination: .storageUsage))""")
contains(modern / "SettingsActions.swift", """case .storageUsage:
            self.trimPush(etgStorageUsageController(context: context))""")
contains(data, """let arguments = DataAndStorageControllerArguments(openStorageUsage: {
        pushControllerImpl?(etgStorageUsageController(context: context))
    }, openNetworkUsage:""")
contains(data, """public func etgStorageUsageController(context: AccountContext) -> ViewController {
    return StorageUsageScreen(context: context, makeStorageUsageExceptionsScreen: { category in
        return storageUsageExceptionsScreen(context: context, category: category)
    })
}""")

ui = [data, classic / "PeerInfoSettingsItems.swift", classic / "PeerInfoScreen.swift",
      classic / "PeerInfoScreenSettingsActions.swift", modern / "SettingsActions.swift", modern / "SettingsRowViews.swift"]
subprocess.run(["swiftc", "-frontend", "-parse", *ui], check=True)

# The pure Swift layout code is the same code used to build the actual v2 tab, not a model copy.
with tempfile.TemporaryDirectory(prefix="etg-cache-settings-") as directory:
    pkg = Path(directory)
    (pkg / "Package.swift").write_text("""// swift-tools-version: 5.9
import PackageDescription
let package = Package(name: "SettingsModel", targets: [
    .target(name: "SettingsModel"), .testTarget(name: "SettingsModelTests", dependencies: ["SettingsModel"])
])
""")
    for group, target, files in [("Sources", "SettingsModel", ["SettingsRows.swift", "SettingsSwitch.swift"]),
                                 ("Tests", "SettingsModelTests", ["SettingsModelTests.swift"])]:
        path = pkg / group / target
        path.mkdir(parents=True)
        for file in files:
            shutil.copyfile(model / group / file, path / file)
    subprocess.run(["swift", "test", "--package-path", str(pkg)], check=True)
print("PASS: classic, Settings v2 and Data and Storage source routes; Swift UI parse; native Settings model tests")
