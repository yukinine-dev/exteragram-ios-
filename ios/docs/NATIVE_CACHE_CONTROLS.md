# Local storage: quick access on iOS

The Android [CachePill](https://github.com/yukinine-dev/exteragram-ios-/blob/b4d852f48f2734a0bee1a74a0939be621612262a/TMessagesProj/src/main/java/com/exteragram/messenger/pillstack/ui/pills/system/CachePill.java) opens CacheControlActivity on tap. This slice ports that **shortcut** to the iOS Settings tab, not Android's pill graphics, background size polling, disk maintenance or message store.

Open **Settings → Storage Usage** (the same translated title/icon as the existing **Data and Storage → Storage Usage** entry). Classic Settings and Settings v2 push Telegram's real StorageUsageScreen for the active account. Nothing is cleared when you tap. The native screen already displays storage by category, supports selective clearing and exposes the native cache-limit, retention and exception controls; those features are reused, **not reimplemented**. Existing accounting, shared versus per-account settings, confirmations and deletion semantics are unchanged. No added filesystem walk, migration, network request, preservation of deleted/expired content or access to account credentials.

## Reproduce

From the repository root with Git, Python 3 and a Swift toolchain:
```sh
d=$(mktemp -d)
python3 ios/tooling/upstream.py fetch-slice "$d/telegram"
python3 ios/tooling/upstream.py apply "$d/telegram"
python3 ios/tooling/cache-settings-proof.py "$d/telegram"
git -C "$d/telegram" diff --check
```

Patch 0002 follows 0001 in the regular overlay application, including full builds. It targets the pinned [Telegram-iOS 13.5](https://github.com/TelegramMessenger/Telegram-iOS/tree/4334a025cfdfcbf10ed5d98d5f07914797e7c19f), does not modify the gitlink and does not change Settings v2 rollout. The host proof checks three source routes and the shared native factory, rejects classic row-ID collisions, parses all six changed UI sources and runs the 16 upstream SettingsModel XTests against the updated model (including the ordered shortcut). **Not** an iOS UI launch, native typecheck, screenshot, real cache eviction or device installation.

Manual acceptance, once the full app runs on a disposable simulator with synthetic media: from the Settings tab open Storage Usage; compare the screen and account with the longer Data and Storage path. Navigate back without clearing; verify storage is unchanged. For the native clear flow, choose only disposable downloaded media, cancel the confirmation once, then optionally confirm on a separate attempt. Do not use a personal account or a device containing personal files to validate this slice.
