# Icon-only tab labels: integration candidate

Android reference: `ExteraConfig.hideNavigationBarLabels`, default false, at parent Android commit `b4d852f48f2734a0bee1a74a0939be621612262a`. This is a narrow presentation adaptation, not a port of Android themes, fonts, or the whole appearance screen.

`overlay/0004-navigation-labels.patch` targets Telegram-iOS commit `4334a025cfdfcbf10ed5d98d5f07914797e7c19f`. It changes only the two actual TabBarComponent selected/unselected item constructions: the existing compact icon layout handles the hidden title, while VoiceOver's item label and the original width measurement remain in place. By default and for malformed settings it behaves like upstream. The preference is app-local and shared between accounts.

**Not integrated yet**: adding the patch alone does not expose a user control. The integrator must apply it after overlay 0001 in a verified clean pinned checkout, include the component source in the sparse source slice, and add this specifier under the appearance group in the existing main-app Settings.bundle Root.plist (not a second bundle):

```xml
<dict>
  <key>Type</key><string>PSToggleSwitchSpecifier</string>
  <key>Title</key><string>ETG_HIDE_TAB_LABELS</string>
  <key>Key</key><string>etg.appearance.hideNavigationBarLabels</string>
  <key>DefaultValue</key><false/>
</dict>
```

Add `"ETG_HIDE_TAB_LABELS" = "Hide tab labels";` to en.lproj/Root.strings and `"ETG_HIDE_TAB_LABELS" = "Скрыть подписи вкладок";` to ru.lproj/Root.strings. Include a localized note to restart the app after changing the setting; live refresh is not implemented. Adjust existing verifier assumptions that require exactly one Settings toggle; verify both keys/defaults individually. Ensure settings bundle is included only in the main app. No in-app settings route is claimed.

Run `python3 ios/tooling/proof-navigation-labels.py /path/to/clean/pinned/telegram` for the pinned-blob/patch/render-site checks and execution of the **actual** Swift preference function. `--static-only` skips Swift execution and is not equivalent. Then build the complete app and test the Settings toggle OFF/ON/OFF and restart through the actual Settings app; inspect compact/wide, RTL, large text, badges, search, selected/unselected icons and VoiceOver on Simulator and a suitable test device. None of those UI or full-client tests are claimed here. Do not ship before completing existing provenance and release gates.
