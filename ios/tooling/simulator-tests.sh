#!/bin/bash
set -euo pipefail
test "$(uname -s)" = Darwin || { echo "A Mac is required." >&2; exit 2; }
# This package has no upstream Bazel/toolchain dependency. Use a standard
# hosted runner for its independent XCTest rather than competing for the full
# build's Xcode 27 image. Both profiles are recorded for reproducibility.
case "${ETG_TEST_LANE:-stable}" in
    stable) export DEVELOPER_DIR=/Applications/Xcode_26.6.app/Contents/Developer
            build=17F113; arch=arm64; model=iPhone-17; runtime=com.apple.CoreSimulator.SimRuntime.iOS-26-5 ;;
    intel) export DEVELOPER_DIR=/Applications/Xcode_16.4.app/Contents/Developer
           build=16F6; arch=x86_64; model=iPhone-16-Pro-Max; runtime=com.apple.CoreSimulator.SimRuntime.iOS-18-5 ;;
    upstream) export DEVELOPER_DIR=/Applications/Xcode_27.1.app/Contents/Developer
              build=27A9275; arch=arm64; model=iPhone-17; runtime=com.apple.CoreSimulator.SimRuntime.iOS-27-0 ;;
    *) echo "Unknown simulator test lane" >&2; exit 2 ;;
esac
test "$(uname -m)" = "$arch" || { echo "Runner architecture differs from selected test lane" >&2; exit 2; }
xcodebuild -version
xcodebuild -version | grep -Fx "Build version $build"
root=$(git rev-parse --show-toplevel)
tmp=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/etg-xctest.XXXXXX")
udid=$(xcrun simctl create ETG-Unit "com.apple.CoreSimulator.SimDeviceType.$model" "$runtime")
trap 'xcrun simctl delete "$udid"' EXIT
xcrun simctl boot "$udid"
xcrun simctl bootstatus "$udid" -b
cd "$root/ios/ETGKit"
plutil -lint Settings.bundle/{Root,Media}.plist Settings.bundle/{en,ru}.lproj/{Root,Media}.strings
xcodebuild -list -json
xcodebuild -scheme ETGKit -destination "platform=iOS Simulator,id=$udid" \
    -derivedDataPath "$tmp/dd" -resultBundlePath "$tmp/tests.xcresult" \
    -parallel-testing-enabled NO test
xcrun xcresulttool get test-results summary --path "$tmp/tests.xcresult" > "$tmp/summary.json"
python3 - "$tmp/summary.json" <<'PY'
import json, sys
s = json.load(open(sys.argv[1]))
if s.get("passedTests", 0) != 16 or s.get("failedTests") != 0 or s.get("skippedTests") != 0:
    raise SystemExit("Unexpected simulator test result: " + str(s))
print("PASS: %d XCTest cases on iOS Simulator; no skips or failures" % s["passedTests"])
PY
