# Hide default greeting sticker: integration candidate

Android reference (commit `b4d852f48f2734a0bee1a74a0939be621612262a`): `ExteraConfig.disableGreetingSticker` defaults false; `ChatsPreferencesActivity` displays the switch; `ChatGreetingsView.java` hides the greeting description and sticker container when disabled, except previews, and retains the title. This adaptation similarly removes the decorative suggestion in an ordinary empty conversation, not actual sent stickers.

`overlay/0007-disable-greeting-sticker.patch` targets Telegram-iOS commit `4334a025cfdfcbf10ed5d98d5f07914797e7c19f`. The app uses its existing localized regular empty-chat placeholder instead of the default greeting content node. No empty clickable sticker or reserved sticker space remains, and the composer and message sending code are unchanged. No custom greeting or business intro is suppressed. Telegram's existing blocked/bot/scam, premium-required, stars-required, group, secret and scheduled branches are unmodified. Missing/malformed preference values behave like upstream.

**Not integrated yet**: adding a patch file alone does not expose a user control. The integrator must apply it in the verified clean pinned overlay sequence and include the component source in the sparse source slice. Add a specifier below the existing main-app Settings.bundle appearance group:

```xml
<dict>
  <key>Type</key><string>PSToggleSwitchSpecifier</string>
  <key>Title</key><string>ETG_DISABLE_GREETING_STICKER</string>
  <key>Key</key><string>etg.appearance.disableGreetingSticker</string>
  <key>DefaultValue</key><false/>
</dict>
```

Localize title: `"ETG_DISABLE_GREETING_STICKER" = "Hide default greeting sticker";` and `"ETG_DISABLE_GREETING_STICKER" = "Скрыть обычный приветственный стикер";`. Document reopening a chat after a setting change. Update existing single-toggle verifier assumptions to verify individual keys and defaults. No in-app settings route is claimed.

Run `python3 ios/tooling/proof-greeting-sticker.py /path/to/clean/pinned/telegram` for the pinned-blob/patch/render-site checks and execution of the **actual** Swift preference function. `--static-only` skips Swift execution. After integrating and building, test Settings OFF/ON/OFF and reopen the same ordinary empty conversation in a suitable isolated test setup. Verify normal OFF greeting, ON localized text-only placeholder, no gap, no invisible tap target, composer intact, narrow/wide and accessibility. Confirm custom/business greetings, scheduled messages, premium/stars-required messaging notices and blocked/scam states remain unchanged without sending messages or contacting real people. No full-client build/UI runtime or physical test is claimed.
