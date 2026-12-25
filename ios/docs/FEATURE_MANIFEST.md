# Safe presentation backlog

Inputs: [pinned Android configuration](https://github.com/yukinine-dev/exteragram-ios-/blob/b4d852f48f2734a0bee1a74a0939be621612262a/TMessagesProj/src/main/java/com/exteragram/messenger/ExteraConfig.kt) and [Telegram iOS 13.5](https://github.com/TelegramMessenger/Telegram-iOS/tree/4334a025cfdfcbf10ed5d98d5f07914797e7c19f). See [integrated slices](INTEGRATION_REVIEW.md) for what is source-integrated in this batch. The table below describes the original candidate backlog, not implementation or runtime proof for every row.

| Slice | Android reference | Candidate iOS integration and acceptance |
|---|---|---|
| 01 · Message-time seconds | `formatTimeWithSeconds`; GeneralPreferencesActivity | Built here: no change by default; Settings writes a local boolean, the date/status node uses the upstream 12/24-hour formatter. Named remaining checks: bubble layout in RTL/large type, scheduled/edited/imported labels and relayout of already-open chat. |
| 02 · Exact post-view count | `disableNumberRounding`; GeneralPreferencesActivity | ChatMessageDateAndStatusNode: localized display for 999/1,000/1,234/1,000,000; never alter the source count. |
| 03 · Decorative empty-chat greeting sticker | `disableGreetingSticker`; ChatsPreferencesActivity | ChatEmptyNodeGreetingChatContent: preserve text, composer, business/custom greetings and empty layout. |
| 04 · Hide side share shortcut | `hideShareButton`; ChatsPreferencesActivity | ChatMessageBubbleItemNode plus sticker variants: remove only the shortcut and its gap. Never change media-protection rules or grant new actions. |
| 05 · Folder-badge visibility | `tabCounterMode`; AppearancePreferencesActivity | ChatListFilterTabContainerNode: change presentation only. Preserve unread counts, notification state and correct VoiceOver. |
| 06 · Icon-only bottom tabs | `hideNavigationBarLabels`; AppNavigationPreferencesActivity | TabBarComponent compact presentation; preserve accessible titles and upstream adaptive layout. |
| 07 · Bounded sticker sizes | `stickerSize`; ChatsPreferencesActivity | Static and animated message sticker nodes: common bounded presets and preserved aspect ratio. Do not change files or decoder limits. |
| 08 · Edited indicator as an icon | `replaceEditedWithIcon`; ChatsPreferencesActivity | Date/status node: the edit remains visible and announced. Preserve author/delivery/edited-date semantics. |
| 09 · Standard chat-list avatar shape | `avatarCorners`; AppearancePreferencesActivity | AvatarNodeClipStyle plus relevant chat-list rows. Preserve forum, archive and other semantic variants. |
| 10 · Message bubble tails | `removeMessageTail`; ChatsPreferencesActivity | ChatMessageBackground and theme graphics: use an independent drawing option, not bubbleless mode. Test selections, masking and grouped messages. |

Each later slice needs its own review, persistent default/restore test, narrow/wide and accessibility evidence on synthetic messages. Add a first-party in-app appearance settings route after the base client is verified; do not make a UI-only mock the shipping implementation. Plugin injection, hidden network-state changes, ads or payment bypasses are not in this backlog.
