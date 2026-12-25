# ETG chat composer options

Two Android exteraGram options mapped to the Telegram-iOS 13.5 chat entry points. Both defaults are **off** on iOS so installing the port does not change ordinary Telegram behavior. These opt-ins change local interactions, not accounts, permissions, server state, or the send pipeline.

- **Hide keyboard when scrolling chat**: an active finger drag in the currently visible chat history dismisses the focused software keyboard or compact emoji/sticker composer using Telegram's own dismissal. The hook uses the interactive drag start shared by ListView and CoreList; it is separate from the callback also fired on programmatic history jumps. Rechecks the same history node and actual drag before acting. Search (including Telegram's separate existing search-dismissal path), poll-option input, recordings, message selection, an active IME marked range, bot keyboards and expanded media panels are left alone. There is no hardware/floating keyboard dismissal guarantee. Draft text, composition mode outside the normal upstream focus change, and send actions are not modified.
- **Add comma after mentions**: selecting a person or channel in the chat's mention suggestion panel inserts comma-space instead of the usual space. This applies to both @username and display-name mentions, but does not put punctuation inside the mention attribute. Bots retain Telegram's existing single space. Typed mentions and search selection are unchanged. This implementation deliberately does not alter mention insertion elsewhere (for example via a profile/context action). It does not send anything.

References: [pinned Android configuration](https://github.com/yukinine-dev/exteragram-ios-/blob/b4d852f48f2734a0bee1a74a0939be621612262a/TMessagesProj/src/main/java/com/exteragram/messenger/ExteraConfig.kt), [Android ChatActivity](https://github.com/yukinine-dev/exteragram-ios-/blob/b4d852f48f2734a0bee1a74a0939be621612262a/TMessagesProj/src/main/java/org/telegram/ui/ChatActivity.java) (interactive scroll and mention selector), [pinned Telegram-iOS 13.5](https://github.com/TelegramMessenger/Telegram-iOS/tree/4334a025cfdfcbf10ed5d98d5f07914797e7c19f). Android code/assets are not copied.

## Integrate into the foundation

This change deliberately does not edit the shared settings bundle, Bazel overlay registry or CI workflow.

1. Register `overlay/0003-composer-preferences.patch` in the upstream overlay verifier and apply list. Add `submodules/TelegramUI/BUILD` and `submodules/TelegramUI/Sources/{Chat/ChatControllerLoadDisplayNode.swift,ChatControllerNode.swift,ChatHistoryListNode.swift,MentionChatInputContextPanelNode.swift}` to the sparse checkout. Do not re-add a path already present in an adjacent slice. The patch adds the ETGKit dependency on `//submodules/TelegramUI:TelegramUI`; if another patch touches this target, retain a single direct dependency and verify the combined patches against the pin.
2. Add `Sources/ETGKit/ComposerPreferences.swift` to the overlay copy allowlist and to the `ETGKit` library's `srcs` in `ios/ETGKit/BUILD`. SwiftPM discovers it and its test file automatically.
3. Add two `PSToggleSwitchSpecifier` entries to the main app Settings bundle with a boolean `DefaultValue` of `false`. Each should have `Type`, `Title`, `Key`, and `DefaultValue`, matching the foundation's conventions. Register the keys against the existing fail-closed Settings verifier (do not loosen exact validation).
   
   | Preference key | Title token | English | Russian |
   | --- | --- | --- | --- |
   | `etg.chats.composer.hideKeyboardOnScroll` | `ETGHideKeyboardOnScroll` | Hide keyboard when scrolling chat | Скрывать клавиатуру при прокрутке чата |
   | `etg.chats.composer.addCommaAfterMention` | `ETGAddCommaAfterMention` | Add comma after mentions | Ставить запятую после упоминаний |
4. Add `python3 ios/tooling/composer-proof.py "$TELEGRAM_SOURCE"` to the host/source check after the real overlay has been applied. Do not package the proof fixtures in either Apple build.

## Verification

Run the overlay check against an exact, clean, detached checkout at `4334a025cfdfcbf10ed5d98d5f07914797e7c19f`. After applying the overlay, run:

```sh
swift test --package-path ios/ETGKit
python3 ios/tooling/composer-proof.py "$TELEGRAM_SOURCE"
git -C "$TELEGRAM_SOURCE" diff --check
```

The host proof first verifies that the callback is only emitted by the actual interactive list hook. It then extracts and compiles the patched Swift callback, native dismissal guard, and exact mention-selection branch against synthetic interface fixtures and the real ETGKit preferences. It exercises opt-in/out, replaced history and cancelled drag, CJK marked text, search/poll/recording/selection exclusions, interactive keyboard, compact/expanded media, username, Unicode display name, entity ranges, channel, bot, and missing query. SwiftPM also tests missing/malformed UserDefaults and live independent toggles. The fixture does not test Telegram's text editing implementation, UIKit event ordering, gestures, Swift/Bazel full-linking, or keyboard animation.

After a complete iOS Simulator build is available, test the actual path using only a synthetic chat and draft. In iOS Settings turn both switches on, then return to the client. Type a draft, drag chat history with the software keyboard open, and verify that the keyboard hides but the exact text/styling is still in the composer. Repeat with the compact sticker panel, expanded panel, a marked Japanese/Chinese composition, and with an on-screen history jump rather than a drag. Exercise both history backends, standard and native rich-text composers, a reply thread/topic switch, and undo after mention selection in an RTL or Unicode draft. Select a human username, a non-username human, a channel and a bot from mention suggestions; only the first three should add punctuation. Verify chat search selects the participant rather than modifying the draft. Repeat with the toggles off to verify upstream behavior. Do not send any test messages; report the tested simulator/runtime separately from physical device behavior.
