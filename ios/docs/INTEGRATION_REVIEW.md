# Integrated development slices
The reviewed batch combines precisely these refs; original gestures/settings remain stock by default and the account/service paths are not replaced.

| Overlay | Feature | reviewed input |
|---|---|---|
| 0001 | Display seconds | foundation c303f39 |
| 0002 | Native cache manager entry | 07d8eec |
| 0003 | Drag keyboard dismissal and comma after selected mention | 9e03197 |
| 0004 | Icon-only tab labels | 149d780 |
| 0005 | Hide visual folder unread badges in both V2 and fallback | cc76948 |
| 0006 | Double-tap seek interval and hide inline camera tile | 60c3a38 |
| 0007 | Hide decorative default greeting sticker | a2a29dc |
| 0009 | Native cache limit presets | 8738a05 |

Build/verification: 445dc09; TinyLID explicit licensed successor abb52a3. The settings package combines the exact expected controls and translation tokens. Source and fixture checks exercise the actual patched code with bounded synthetic inputs; they do not prove full UIKit/Bazel build, Apple signing, installation, service login or a complete exteraGram port. For device build selection and no-distribution boundary see [build checks](CLIENT_BUILD_CHECK.md). For dependency rights see [provenance](LICENSING_AND_PROVENANCE.md).
