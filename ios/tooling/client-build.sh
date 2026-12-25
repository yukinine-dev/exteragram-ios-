#!/bin/bash
# Developer-unsigned device archive or installed simulator app. Never a release.
set -euo pipefail
case "${1:-}" in
  device) cfg=debug_arm64; platform=IOS ;;
  simulator) cfg=debug_sim_arm64; platform=IOSSIMULATOR ;;
  *) echo 'Usage: bash ios/tooling/client-build.sh device|simulator' >&2; exit 64 ;;
esac
test "$(uname -s)/$(uname -m)" = Darwin/arm64 || { echo 'Requires an Apple Silicon Mac with Xcode 27.1' >&2; exit 2; }
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode_27.1.app/Contents/Developer}"
xcodebuild -version | grep -Fx 'Build version 27A9275'
root=$(git rev-parse --show-toplevel)
work=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/etg-client.XXXXXX")
echo "Disposable build directory: $work"
free=$(df -Pk "$work" | awk 'END{print $4}')
test "$free" -ge 12582912 || { echo 'Less than 12 GiB free before checkout; cold builds can need substantially more.' >&2; exit 2; }
src="$work/telegram"
python3 "$root/ios/tooling/upstream.py" fetch-slice "$src"
git -C "$src" sparse-checkout disable
git -C "$src" submodule update --init --recursive --depth 1 --jobs 4
git -C "$src" submodule status --recursive > "$work/gitlinks"
! grep -Eq '^[-+U]' "$work/gitlinks" || { echo 'Unresolved or changed submodule' >&2; exit 1; }
python3 "$root/ios/tooling/upstream.py" apply "$src"
python3 "$root/ios/tooling/tinylid_upgrade.py" upgrade-full "$src"
cd "$src"
# Make.py's build parser does not expose generateProject's switches. Add rules
# only to this disposable workspace RC (without replacing upstream compiler flags).
printf '\nbuild --//Telegram:disableExtensions\nbuild --//Telegram:disableProvisioningProfiles\n' >> .bazelrc
if [ "$1" = device ]; then
    # rules_apple's deferred-signing feature. No device installations, private
    # keys, fake certificates, profile patching or modifications of iOS.
    printf 'build --features=disable_legacy_signing\n' >> .bazelrc
fi
# Nonfunctional API fixture. No owner credentials may enter public CI.
bundle=org.example.etg.buildcheck
cat > "$work/config.json" <<'JSON'
{"bundle_id":"org.example.etg.buildcheck","api_id":"0","api_hash":"00000000000000000000000000000000","team_id":"0000000000","is_internal_build":"true","is_appstore_build":"false","appstore_id":"0","app_specific_url_scheme":"etgbuildcheck","premium_iap_product_id":"","enable_siri":false,"enable_icloud":false}
JSON
python3 -u build-system/Make/Make.py --bazelUserRoot="$work/bazel" build --lock \
    --configurationPath="$work/config.json" --xcodeManagedCodesigning \
    --buildNumber=1 --configuration="$cfg" --target=//Telegram:Telegram
ipa=bazel-bin/Telegram/Telegram.ipa
test -s "$ipa"
unzip -tq "$ipa"
ditto -x -k "$ipa" "$work/product"
app="$work/product/Payload/Telegram.app"
readplist() { /usr/libexec/PlistBuddy -c "Print $1" "$2/Info.plist"; }
test "$(readplist CFBundleIdentifier "$app")" = "$bundle"
test -z "$(find "$app" \( -name '*.mobileprovision' -o -name '*.appex' -o -name '*.p12' \) -print)"
test ! -d "$app/Watch"
python3 "$root/ios/tooling/settings_contract.py" "$app/Settings.bundle/Root.plist"
python3 "$root/ios/tooling/camera-font-proof.py" product "$app"
check_binary() {
    local exe="$1"
    test "$(xcrun lipo -archs "$exe")" = arm64
    xcrun vtool -show-build "$exe" | grep -Eq "^[[:space:]]*platform $platform[[:space:]]*$"
    if [ "$platform" = IOS ]; then
        local details
        if details=$(LC_ALL=C /usr/bin/codesign -dv --verbose=4 "$exe" 2>&1); then
            # The arm64 linker may add an ad-hoc Mach-O signature; it is not a
            # developer signature and does not authorize device installation.
            grep -q '^Signature=adhoc' <<<"$details"
        else
            grep -q 'not signed at all' <<<"$details"
        fi
    fi
}
check_binary "$app/$(readplist CFBundleExecutable "$app")"
# Reject mixed simulator/device outputs, including nested Mach-O libraries.
python3 - "$app" > "$work/files" <<'PY'
from pathlib import Path
import os,sys
# Inspect every file without starting a separate process for each plist/image.
magic = {bytes.fromhex(m) for m in ("cefaedfe","cffaedfe","feedface","feedfacf","cafebabe","bebafeca","cafebabf","bfbafeca")}
for p in Path(sys.argv[1]).rglob("*"):
    if p.is_file():
        with p.open("rb") as f:
            if f.read(4) in magic:
                sys.stdout.buffer.write(os.fsencode(p)+b"\0")
PY
while IFS= read -r -d '' f; do
    check_binary "$f"
done < "$work/files"
if [ "$1" = simulator ]; then
    udid=$(xcrun simctl create ETG-Client-Build com.apple.CoreSimulator.SimDeviceType.iPhone-17 com.apple.CoreSimulator.SimRuntime.iOS-27-0)
    trap 'xcrun simctl delete "$udid"' EXIT
    xcrun simctl boot "$udid"
    xcrun simctl bootstatus "$udid" -b
    xcrun simctl install "$udid" "$app"
    xcrun simctl get_app_container "$udid" "$bundle" app
    echo "PASS: simulator bundle installed; not launched"
else
    cp "$ipa" "$work/ETG-device-developer-unsigned.ipa"
    if [ -n "${GITHUB_OUTPUT:-}" ]; then printf 'device_ipa=%s\n' "$work/ETG-device-developer-unsigned.ipa" >> "$GITHUB_OUTPUT"; fi
    shasum -a 256 "$work/ETG-device-developer-unsigned.ipa"
    echo 'PASS: device ARM64 developer-unsigned archive. No installation, account, login, signing or redistribution.'
fi
