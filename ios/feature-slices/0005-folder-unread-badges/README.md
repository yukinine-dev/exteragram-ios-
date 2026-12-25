# Slice 05: hide unread badges on chat-folder tabs

Ports the visual **Hidden** choice of Android's `tabCounterMode`. Android
defaults to `ALL` and also offers `UNMUTED`. Telegram for iOS delivers a
total and a Boolean flag for unmuted activity to this node, not an unmuted
total. This slice does not approximate that mode or change the count pipeline.

Design references (not imported): [Android config](https://github.com/yukinine-dev/exteragram-ios-/blob/b4d852f48f2734a0bee1a74a0939be621612262a/TMessagesProj/src/main/java/com/exteragram/messenger/ExteraConfig.kt),
[Android tab callback](https://github.com/yukinine-dev/exteragram-ios-/blob/b4d852f48f2734a0bee1a74a0939be621612262a/TMessagesProj/src/main/java/org/telegram/ui/DialogsActivity.java#L3871-L3884),
[upstream V2 header](https://github.com/TelegramMessenger/Telegram-iOS/blob/4334a025cfdfcbf10ed5d98d5f07914797e7c19f/submodules/TelegramUI/Components/ChatList/ChatListV2Screen/Sources/ChatListV2ScreenFolders.swift),
and [upstream fallback header](https://github.com/TelegramMessenger/Telegram-iOS/blob/4334a025cfdfcbf10ed5d98d5f07914797e7c19f/submodules/ChatListUI/Sources/ChatListControllerNode.swift).

After integration, the switch is **iOS Settings → Apps → [the host app] →
Chat Folders → Hide unread badges**. The default is off. A changed value is
read on the next tab layout and when the app becomes active. The original
count stays available to VoiceOver; app icons, push notifications, list rows,
filter contents and read state retain their upstream behavior. Hidden visual
badges reserve no width alongside the titles. Both production chat list
paths use their own mapping into the unmodified `HorizontalTabsComponent`.
The setting does not target peer pickers or the bottom Chats tab. Neither
production path gives the `All Chats` folder a badge upstream; none is added.

## Integration into foundation

1. Inspect the paths in `ios/overlay/0005-folder-unread-badges.patch` and add
   them to the pinned source slice in `ios/tooling/upstream.py`: two Bazel
   targets and the three edited Swift sources. The proof also expects the
   unmodified `submodules/TelegramUI/Sources/SharedAccountContext.swift`,
   `HorizontalTabsComponent/Sources/HorizontalTabsComponent.swift` under
   `submodules/TelegramUI/Components/`, and `ChatListV2ScreenComponent.swift`
   in the V2 screen's Sources directory. Check and apply patch 0005 along
   with the other overlays.
2. Materialize `Sources/ETGKit/FolderBadgePreference.swift` with the other
   ETGKit sources and include it in the ETGKit Bazel target. SwiftPM picks up
   the source and tests without a package manifest change.
3. Append the two `PreferenceSpecifiers` from this fragment's `Root.plist`
   into the existing Settings bundle root array; append the keys and localized
   values from `en.json` and `ru.json` into their `Root.strings`. Keep the one
   existing main-app bundle import and make its verifier accept the additional
   default-off Boolean.
4. From the repository root run `swift test --package-path ios/ETGKit` and
   `python3 ios/tooling/folder-badges-proof.py --integrated <patched-checkout>`.
   Without `--integrated`, the proof checks the standalone Settings fragment.
   The source proof parses the real patched headers, checks the upstream
   screen factory and compiles/runs their actual mapping code against
   synthetic inputs. It checks both visual states and the independent
   accessibility value; neither test runs UIKit.

## Remaining iOS check

On a disposable Simulator app with a synthetic unread folder, repeat on both
the V2 and fallback chat lists where available. Switch on the
native setting and return to Chats. Confirm badges disappear with no reserved
gap, tab selection/reordering work, and VoiceOver still reads the unchanged
counts. Switch off and check badges return, including a count changed while
hidden. Check zero/positive counts, compact/wide widths, RTL and app relaunch.
This feature branch does not claim that a complete UIKit build, Simulator
interaction, or physical-device/app signing was verified.
