# Licensing, provenance and release gates

Reviewed 2026-12-25 UTC. The source foundation is not cleared for binary redistribution. This checklist is not a warranty or legal advice.

| Input | Evidence | Scope |
|---|---|---|
| Android 13.2.2 reference at `b4d852f` | [LICENSE](https://github.com/yukinine-dev/exteragram-ios-/blob/b4d852f48f2734a0bee1a74a0939be621612262a/LICENSE), [ADDITIONAL_TERMS](https://github.com/yukinine-dev/exteragram-ios-/blob/b4d852f48f2734a0bee1a74a0939be621612262a/ADDITIONAL_TERMS.md) | GPLv3-or-later for exteraGram material, with additional terms for its own package, plugins SDK and authored changes. That is not every third-party component. The first independent Swift implementation references a visible preference, rather than importing Android code, strings or graphics. |
| Telegram for iOS at `4334a025` | [Telegram apps/source declaration](https://telegram.org/apps#source-code), [pinned README](https://github.com/TelegramMessenger/Telegram-iOS/blob/4334a025cfdfcbf10ed5d98d5f07914797e7c19f/README.md) | Telegram identifies the iOS app as GPLv2-or-later. There is no root LICENSE/LICENCE or ADDITIONAL_TERMS at the checked commit; don't invent one. Preserve all component-specific notices. |

GPLv2-or-later permits selecting its GPLv3 option for a combined derivative. This does **not** relicense third-party components; verify imported code, linked binaries, build inputs, fonts, translations and assets individually. Keep original copyright/attribution, license and no-warranty notices, include full applicable texts, and mark local modifications and dates. The [manifest](../provenance/source-manifest.json) identifies the source roots, their evidence and direct upstream gitlinks; each direct remote commit/tree was resolved, and none of their roots declares another .gitmodules. This is not a full build-dependency/asset inventory. Thirteen direct sources have named root license files (their blob IDs are in the manifest). One concrete open item is the pinned [tinylid source and model](https://github.com/dkaraush/tinylid/tree/dc720ee2289ff0cbf5959a888294be1b928ac072): no explicit license in its root files/README/Cargo.toml was identified. Verify terms and actual binary inclusion before redistribution; do not infer a grant, a prohibition or redistribution clearance from this flag.

## TinyLID downstream source selection

The untouched official gitlink remains `dc720ee2289ff0cbf5959a888294be1b928ac072`. ETG's **full** builds explicitly select [author revision 64739ce](https://github.com/dkaraush/tinylid/tree/64739ceb84a49d2b57bf2b017ac5a70cb6659a4f) only after verifying the complete original checkout and applying the port overlay. The author's [comparison](https://github.com/dkaraush/tinylid/compare/dc720ee2289ff0cbf5959a888294be1b928ac072...64739ceb84a49d2b57bf2b017ac5a70cb6659a4f) changes exactly Cargo.toml, LICENSE and src/kernels.rs. Cargo.toml identifies GPL-3.0-or-later and the license is retained verbatim [here](../notices/TinyLID-GPL-3.0.txt). The C header and model have identical Git blob hashes. The source change adds an ARMv7 Android/Linux-specific kernel; the existing AArch64 implementation is unchanged. The source manifest records both exact trees, evidence hashes, and the pinned corresponding dependency source URL. The chosen revision is not a silent upstream gitlink update.

The [pinned Telegram TinyLID target](https://github.com/TelegramMessenger/Telegram-iOS/blob/4334a025cfdfcbf10ed5d98d5f07914797e7c19f/third-party/tinylid/BUILD) links the Rust library but declares the model resource for host tests only; the app obtains a server model during the separate supported feature. This does not independently establish rights to the trained model or approve every build dependency. The baseline original code is for internal comparison only. Preserve original notices, provide all source at exact revisions including this override, and independently review distribution terms; the release gate remains closed.

## Bundled camera font assets

The pinned Telegram-iOS source includes two Apple-designed camera fonts under `submodules/TelegramUI/Resources/Fonts/`. Their OpenType name tables identify Apple Inc. and the SFCamera family, with use subject to the applicable iOS software license. The exact upstream Git blobs are:

- `AremacFS-Regular.otf`: `bb02badf76a10bf9b404c9f8e40f1edba5bd40c2` (44,204 bytes).
- `AremacFS-Semibold.otf`: `ae36bb6c9f9fce1c9bea55a20869ced4a5f096f7` (44,468 bytes).

[Apple TN3214](https://developer.apple.com/documentation/technotes/tn3214-validating-the-fonts-you-ship-in-your-app?changes=latest_major) advises apps not to redistribute Apple-designed fonts and to use public system font APIs instead. ETG's overlay 0010 excludes precisely these two copies from TelegramUIResources, removes their UIAppFonts registration, and keeps the existing camera-design API with a weighted system font rather than the encoded font-name lookup. Source and product checks cover the two known copies (including an exact renamed blob in the extracted ETG app). The original upstream checkout remains a pinned reference; do not redistribute those font bytes in a source delivery without rights. The unmodified upstream simulator comparison remains internal and is not an ETG product. These checks do not clear all assets, font rights or distribution channels; the release gate remains closed.

## Identity and visible attribution

“ETG” is a development codename, not a cleared trademark. Use independent branding and an original icon. Do not copy exteraGram's name/logo as this fork's public identity, Telegram's paper-plane logo or language implying endorsement. The current stock upstream app identity is **not** the future distributable identity. Do not distribute that Simulator build. For a real API client, disclose its independent and unofficial status and the use of Telegram's API/ecosystem in onboarding and in store descriptions.

Suggested future About/Legal copy (not a claim that the foundation package is already a network client):

> ETG is an independently developed, unofficial messaging client using the Telegram API. It is not endorsed by Telegram or the exteraGram authors. Based on [Telegram for iOS](https://github.com/TelegramMessenger/Telegram-iOS). Feature reference: [exteraGram](https://github.com/exteraSquad/exteraGram).

If covered exteraGram material is actually adapted, explicitly attribute and link it visibly alongside application name/version/legal information and mark the modified version. Supply proper copyright notices, no-warranty notices and full applicable license texts, and a working Source link to the **exact** corresponding source for that binary; a generic upstream URL is insufficient.

## API credentials and behavior

Read [Telegram API terms](https://core.telegram.org/api/terms) and [credential registration guidance](https://core.telegram.org/api/obtaining_api_id). Only the project's own API ID/hash may be used for a networked app. No sample keys from another app, captured sessions or borrowed signing identities. Store actual configuration privately: do not log it or include it in public source, workflow artifacts or support dumps. Do not treat credentials inside an eventual client binary as a secret-based authorization boundary.

Preserve expected messaging behavior and user consent: no “ghost” mode, suppression of typing/read/online status, retention of disappearing content against its semantics, or replacement of local settings with paid-service bypasses. Keep sponsored channel message support. Avoid Telegram-platform data for model training/development contrary to the current terms. Recheck terms at release. Document actual monetization and data practices.

## Before distributing

- Complete a per-component source/asset/license inventory, including recursive gitlinks and archives: origin, exact revision/hash, relevant paths, authors, notices, modifications and compatibility. Missing evidence is a blocker, not permission.
- Prepare the exact Corresponding Source including patches, dependencies, build/install scripts and full applicable license/terms texts. Provide source on equivalent accessible terms alongside the binary; record unambiguous commit, binary/source checksums and verify a clean build.
- Complete public identity/branding review and visible attribution. Independently validate the owner's Telegram credentials, Apple bundle IDs, permitted entitlements, signing and provisioning through the normal Apple channel.
- Review [Apple's App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/), the applicable channel agreement, GPL obligations and local law together. Neither sideloading nor upstream's App Store presence guarantees approval or compatibility.
- Complete a privacy/security/accessibility review with synthetic data before real-user testing. No user account, official endorsement, signed binary or clearance is supplied by this PR.
