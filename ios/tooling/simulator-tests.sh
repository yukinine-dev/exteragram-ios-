#!/bin/bash
set -euo pipefail
test "$(uname -s)/$(uname -m)" = Darwin/arm64 || { echo "An arm64 Mac is required." >&2; exit 2; }
export DEVELOPER_DIR=/Applications/Xcode_27.1.app/Contents/Developer
xcodebuild -version | grep -Fx 'Build version 27A9275'
root=$(git rev-parse --show-toplevel)
tmp=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/etg-xctest.XXXXXX")
udid=$(xcrun simctl create ETG-Unit com.apple.CoreSimulator.SimDeviceType.iPhone-17 com.apple.CoreSimulator.SimRuntime.iOS-27-0)
trap 'xcrun simctl delete "$udid"' EXIT
xcrun simctl boot "$udid"
xcrun simctl bootstatus "$udid" -b
cd "$root/ios/ETGKit"
plutil -lint Settings.bundle/Root.plist Settings.bundle/{en,ru}.lproj/Root.strings
xcodebuild -list -json
xcodebuild -scheme ETGKit -destination "platform=iOS Simulator,id=$udid" \
    -derivedDataPath "$tmp/dd" -resultBundlePath "$tmp/tests.xcresult" \
    -parallel-testing-enabled NO test
xcrun xcresulttool get test-results summary --path "$tmp/tests.xcresult" > "$tmp/summary.json"
python3 - "$tmp/summary.json" <<'PY'
import json, sys
s = json.load(open(sys.argv[1]))
if s.get("passedTests", 0) < 6 or s.get("failedTests") != 0 or s.get("skippedTests") != 0:
    raise SystemExit("Unexpected simulator test result: " + str(s))
print("PASS: %d XCTest cases on iOS Simulator; no skips or failures" % s["passedTests"])
PY
