#!/bin/bash
# Builds only for Apple Simulator. Never launches a network client or exports a distributable IPA.
set -euo pipefail
# No argument preserves the local warm upstream→ETG build. CI runs one lane per job.
case "$#:${1-}" in
    0:) modes=(upstream etg) ;;
    1:upstream|1:etg) modes=("$1") ;;
    *) echo 'Usage: bash ios/tooling/full-simulator.sh [upstream|etg]' >&2; exit 64 ;;
esac
test "$(uname -s)/$(uname -m)" = Darwin/arm64 || { echo "An arm64 Mac is required." >&2; exit 2; }
export DEVELOPER_DIR=/Applications/Xcode_27.1.app/Contents/Developer
xcodebuild -version | grep -Fx 'Build version 27A9275'
root=$(git rev-parse --show-toplevel)
revision=$(git -C "$root" rev-parse HEAD)
if [ -n "${ETG_CI_EXPECTED_SHA:-}" ] && [ "$revision" != "$ETG_CI_EXPECTED_SHA" ]; then
    echo 'STOP: checkout differs from the requested revision' >&2; exit 1
fi
printf 'Full Simulator check at %s: %s\n' "$revision" "${modes[*]}"
tmp=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/etg-full.XXXXXX")
free_kib=$(df -Pk "$tmp" | awk 'END{print $4}')
echo "Free space at start: $free_kib KiB (project safety floor: 12 GiB, not a build-size guarantee)"
if [ "$free_kib" -lt 12582912 ]; then echo "STOP: insufficient temporary disk space to start the full client build" >&2; exit 2; fi
# Resolve the exact runtime/device before a cold build, but do not boot it during compilation.
udid=
cleanup_sim() { if [ -n "$udid" ]; then xcrun simctl delete "$udid"; fi; }
trap cleanup_sim EXIT
udid=$(xcrun simctl create ETG-Full com.apple.CoreSimulator.SimDeviceType.iPhone-17 com.apple.CoreSimulator.SimRuntime.iOS-27-0)
test -n "$udid"
src="$tmp/Telegram-iOS"
python3 "$root/ios/tooling/upstream.py" fetch-slice "$src"
git -C "$src" sparse-checkout disable
git -C "$src" submodule update --init --recursive --depth 1 --jobs 4
git -C "$src" submodule status --recursive > "$tmp/recursive-gitlinks.txt"
if grep -E '^[-+U]' "$tmp/recursive-gitlinks.txt"; then echo 'STOP: a required gitlink differs' >&2; exit 1; fi
echo "Resolved $(wc -l < "$tmp/recursive-gitlinks.txt") recursive gitlinks"
export BAZELRC="$tmp/simulator.bazelrc"
printf '%s\n' 'build --//Telegram:disableProvisioningProfiles' 'build --//Telegram:disableExtensions' > "$BAZELRC"
cat > "$tmp/config.json" <<'JSON'
{
  "bundle_id": "org.example.etg.simulator", "api_id": "0", "api_hash": "00000000000000000000000000000000",
  "team_id": "0000000000", "is_internal_build": "true", "is_appstore_build": "false",
  "appstore_id": "0", "app_specific_url_scheme": "etgsimulator", "premium_iap_product_id": "",
  "enable_siri": false, "enable_icloud": false
}
JSON
# These are deliberately unusable values, not Telegram/Apple credentials.
# Make.py requires a signing source even for a simulator. No developer account or keychain import is used.
cd "$src"
for mode in "${modes[@]}"; do
    if [ "$mode" = etg ]; then
        python3 "$root/ios/tooling/upstream.py" apply "$src"
        python3 "$root/ios/tooling/tinylid_upgrade.py" upgrade-full "$src"
    fi
    echo "::group::Build $mode //Telegram:Telegram (Simulator only)"
    python3 -u build-system/Make/Make.py --bazelUserRoot="$tmp/bazel" build --lock \
        --configurationPath="$tmp/config.json" --xcodeManagedCodesigning \
        --buildNumber=1 --configuration=debug_sim_arm64 --target=//Telegram:Telegram
    ditto -x -k bazel-bin/Telegram/Telegram.ipa "$tmp/product-$mode"
    app="$tmp/product-$mode/Payload/Telegram.app"
    bundle=$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$app/Info.plist")
    test "$bundle" = org.example.etg.simulator
    exe=$(/usr/libexec/PlistBuddy -c 'Print CFBundleExecutable' "$app/Info.plist")
    xcrun vtool -show-build "$app/$exe" | grep -Eq '^[[:space:]]*platform IOSSIMULATOR[[:space:]]*$'
    if [ "$mode" = etg ]; then
        python3 "$root/ios/tooling/settings_contract.py" "$app/Settings.bundle/Root.plist"
        python3 "$root/ios/tooling/camera-font-proof.py" product "$app"
    fi
    # Record actual compilation even if starting Apple's simulator is unavailable.
    echo "PASS: $mode compiled as IOSSIMULATOR; install follows"
    if [ "$mode" = "${modes[0]}" ]; then
        xcrun simctl boot "$udid"
        xcrun simctl bootstatus "$udid" -b
    fi
    xcrun simctl install "$udid" "$app"
    xcrun simctl get_app_container "$udid" "$bundle" app
    echo "PASS: $mode compiled, verified as IOSSIMULATOR and installed; not launched"
    echo "::endgroup::"
done
