# ETG · iOS port foundation

This directory targets a real Telegram for iOS source tree. The Android Java/Kotlin/Gradle tree remains the feature reference, not an Xcode project. This is **not** a complete messaging client release, a signed IPA or an invitation to install anything on a personal device.

## Integrated slices

See [batch source-integrated features and reviewed refs](docs/INTEGRATION_REVIEW.md). This is still a development build, not a fully ported or released client.

## What changes in the first slice

A fresh installation displays chat times exactly as upstream does. Opt in under **iOS Settings → Apps → [the eventual host app] → Show seconds in message times** (Russian and English labels). Reopen the chat to lay out existing bubbles again. The setting is local to that app installation, shared across its accounts, off when missing or malformed, and reversible. It changes only how the supplied timestamp is formatted, not the timestamp, read/typing state, data sent to Telegram or advertising. This is a source-integrated switch; the phone path is not a claim that an installable build has been shipped. App Store branding, onboarding, attribution, accessibility/layout snapshots and releases have separate gates.

- [Official base, release-13.5](https://github.com/TelegramMessenger/Telegram-iOS/tree/4334a025cfdfcbf10ed5d98d5f07914797e7c19f), pinned as `ios/vendor/Telegram-iOS` (gitlink). Master/Gradle never select the iOS dependency. The upstream includes the full Telegram client and its own nested repositories.
- Android reference only: [`formatTimeWithSeconds`, off by default](https://github.com/yukinine-dev/exteragram-ios-/blob/b4d852f48f2734a0bee1a74a0939be621612262a/TMessagesProj/src/main/java/com/exteragram/messenger/ExteraConfig.kt). No Android source or assets are copied into the iOS module.
- [ETGKit](ETGKit/) owns a typed local preference, a native Settings bundle and the Bazel target. The same Swift source runs in SwiftPM tests and in the overlaid upstream target.
- [One reviewable patch](overlay/0001-message-time-precision.patch) links ETGKit to Telegram's actual chat date/status target, passes `withSeconds:` to its existing formatter for regular/full/edited/imported times, and packages Settings.bundle only in the main app. Telegram still decides what a timestamp means, its timezone and its 12/24-hour form; special schedule/ad labels are not replaced.
- [Source lock](provenance/source-manifest.json) records the release, tag object, full SHA and all 14 direct upstream gitlinks, including independently resolved commit/tree and root-notice evidence. This does not claim that every transitive license has been approved. See [licensing](docs/LICENSING_AND_PROVENANCE.md) and [feature backlog](docs/FEATURE_MANIFEST.md).

## Start at repository root

```sh
swift test --package-path ios/ETGKit
# Verifies the pinned commit/tree/gitlinks and dry-runs the overlay on a tiny official checkout:
tmp=$(mktemp -d)
python3 ios/tooling/upstream.py fetch-slice "$tmp/telegram"
python3 ios/tooling/upstream.py apply "$tmp/telegram"
python3 ios/tooling/formatter-proof.py "$tmp/telegram"
git -C "$tmp/telegram" diff --stat
```

The slice fetches only the relevant tracked source files; it is **not** enough to build the full Telegram app. Applying changes requires a clean detached checkout outside this repository. An already-applied, wrong-pin or dirty checkout is rejected rather than overwritten. The gitlink in this repository is never patched in place. If you want the normal clean official checkout for inspection:

```sh
git submodule update --init --depth 1 -- ios/vendor/Telegram-iOS
python3 ios/tooling/upstream.py verify ios/vendor/Telegram-iOS
```

Do not recursively initialize the **Android parent** repository to build iOS. Only the full script initializes nested submodules *inside* the official Telegram-iOS checkout.

## What each test can establish

1. **Host tests:** isolated temporary suites exercise default/read/write/reset, wrong types, an external Settings write, retention by a new reader, and independent stores. The formatter proof compiles the **actual two upstream formatter functions** and the patched expression with a type-only date-format fixture; it checks midnight/noon, AM/PM and 24-hour output at fixed UTC times plus the two opt-in states of the upstream schedule-when-online placeholder. It does not link TelegramCore or simulate a chat server.
2. **Apple Simulator XCTest:** `bash ios/tooling/simulator-tests.sh` has two independent CI lanes: standard macOS 26/arm64, Xcode 26.6 (17F113), iPhone 17/iOS 26.5; and standard macOS 15/Intel, Xcode 16.4 (16F6), iPhone 16 Pro Max/iOS 18.5. Locally use `ETG_TEST_LANE=stable|intel|upstream` (pick one); upstream is Xcode 27.1/iOS 27.0. These are simulated OS/device pairs, not physical phones. It lints the Settings bundle and runs ETGKit tests with a no-skip assertion. No signatures, devices, accounts or networked app launches are needed. This suite is not a full app build.
3. **Complete Simulator builds, separately:** `bash ios/tooling/full-simulator.sh` requires an arm64 macOS 27 build host, Xcode 27.1, the specified runtime, Git, Python 3, network for public source/toolchain dependencies and substantial temporary disk space. It checks out the official pin and nested gitlinks, builds unmodified `//Telegram:Telegram` first, then the ETG overlay, verifies the Mach-O simulator platform and installs each result into a new disposable simulator **without launching it**. ETG must also contain the real switch's Settings.bundle. The script does not read accounts, use real API credentials, load a signing key, upload an app or change iOS. The synthetic fixture cannot log in. Upstream extensions are disabled in this main-app baseline, not silently counted as validated. No output is a device IPA. Allow a cold dependency/tool build to take time; script leaves the temporary checkout available for diagnosis.
4. **Not established** by any of those checks: real sign-in, actual account/chat UI, live relayout of existing bubbles, extension/widget/watch support, device signing, publishability or a complete exteraGram port. Layout/snapshot tests should cover narrow chats, larger type, RTL and the neighbouring delivery marks before enabling this in a release.

The draft-PR workflow runs the cheap source and simulator tests on relevant updates and requests both full builds on the dedicated same-repository foundation PR. A skipped, queued or failed job is not evidence that the full app compiled. The heavyweight command is also reproducible directly on an appropriately provisioned Mac; it has no dependency on GitHub Actions credentials. [Workflow](../.github/workflows/ios-foundation.yml).

## Before any networked or device build

Use your own Telegram API application credentials, independently cleared identity/assets and your own registered bundle IDs. Follow the [pinned upstream build guide](https://github.com/TelegramMessenger/Telegram-iOS/blob/4334a025cfdfcbf10ed5d98d5f07914797e7c19f/README.md) with **your** local configuration and proper Apple signing/profiles for the selected channel. Never paste secrets into a PR or use the simulator fixture for a real connection. Verify matching corresponding source, licenses, privacy disclosures, terms and entitlement scope first. No real login, send action or physical-device installation is part of this phase.

## Build an internal developer-unsigned device archive

See [one-client build checks](docs/CLIENT_BUILD_CHECK.md) for the separate device/simulator commands, CI triggers, archive verification and limitations. Neither the presence of the workflow nor a passing Linux preflight proves an iOS build or produces a signed release.
