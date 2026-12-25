#!/usr/bin/env python3
"""Compile the patched gallery gesture and camera branch with type-only fixtures.

Usage: python3 ios/tooling/media-presentation-proof.py /path/to/overlaid/Telegram-iOS
This checks real picked source, not a simulator, controller rendering, or camera hardware.
"""
import plistlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def excerpt(text, start, end):
    first = text.index(start)
    last = text.index(end, first + len(start))
    return text[first:last]


def validate_settings(ios):
    root = plistlib.loads((ios / "integration/media-settings-root.plist").read_bytes())
    assert root == [{"Type": "PSChildPaneSpecifier", "Title": "ETG_MEDIA_SETTINGS", "File": "Media"}]
    bundle = ios / "ETGKit/Settings.bundle"
    pane = plistlib.loads((bundle / "Media.plist").read_bytes())
    assert pane["StringsTable"] == "Media"
    items = pane["PreferenceSpecifiers"]
    seek, camera = [item for item in items if "Key" in item]
    assert seek["Type"] == "PSMultiValueSpecifier" and camera["Type"] == "PSToggleSwitchSpecifier"
    assert seek["Key"] == "etg.media.gallery.doubleTapSeek"
    assert seek["Values"] == ["5", "10", "15", "30"] and seek["DefaultValue"] == "15"
    assert camera["Key"] == "etg.media.attachment.hideCameraTile" and camera["DefaultValue"] is False
    labels = set(seek["Titles"])
    assert len(labels) == len(seek["Values"])
    labels.update(item[key] for item in items for key in ("Title", "FooterText") if key in item)
    for loc in ("en", "ru"):
        localized = (bundle / f"{loc}.lproj/Media.strings").read_text()
        keys = re.findall(r'^"([^\"]+)"\s*=\s*"[^\"]+";\s*$', localized, re.M)
        assert len(keys) == len(labels) and set(keys) == labels, loc
    print("PASS: native media Settings child-pane and EN/RU key parity", flush=True)


def main():
    ios = Path(__file__).resolve().parents[1]
    checkout = Path(sys.argv[1]).resolve()
    validate_settings(ios)
    base = checkout / "submodules"
    gallery_source = (base / "GalleryUI/Sources/Items/UniversalVideoGalleryItem.swift").read_text()
    picker_source = (base / "MediaPickerUI/Sources/MediaPickerScreen.swift").read_text()
    camera_source = (base / "TelegramUI/Components/ChatMediaSend/Sources/MediaPickerCameraCell.swift").read_text()

    gesture = excerpt(gallery_source, "    override func contentDoubleTapAction(location: CGPoint) -> Bool {",
                      "    override func screenFrameUpdated(")
    assert "MediaPresentationPreference()" in gesture
    assert "seekForward?(15.0)" not in gesture and "seekBackward?(15.0)" not in gesture
    buttons = excerpt(gallery_source, "                seek: { [weak self] isForward in",
                      "                accessibilityStrings:")
    assert "seekForward?(15.0)" in buttons and "seekBackward?(15.0)" in buttons

    camera_subject = excerpt(picker_source, "        var cameraCellSubject: MediaPickerCameraCellSubject {",
                            "        var isFilesMode:")
    camera_preference = excerpt(picker_source, "            self.etgHidesAttachmentCameraTile = MediaPresentationPreference()",
                                "            var assetType:")
    camera_branch = excerpt(picker_source, "            let cameraCellBranch = mediaPickerCameraCellBranch(",
                            "            self.cameraCellBranch = cameraCellBranch")
    camera_branches = excerpt(camera_source, "public enum MediaPickerCameraCellSubject",
                              "public func mediaPickerCameraCellPreviewSize(")
    request_no_photos = excerpt(picker_source, "            switch state {\n            case let .noAccess(cameraAccess):",
                                "            case let .assets(fetchResult, preload, drafts, mediaAccess, cameraAccess):")
    assert "requestCameraAccess()" in request_no_photos and "etgHidesAttachmentCameraTile" not in request_no_photos
    assert "if !self.etgHidesAttachmentCameraTile, !stories, case .notDetermined = cameraAccess" in picker_source
    assert "hasCamera: cameraRect != nil" in picker_source

    fixture = """
import Foundation

struct Message {
    var id = 1
    var adAttribute: Bool? = nil
    var containsSecretMedia = false
    var copyProtected = false
    var paidContent: Bool? = nil
    func isCopyProtected() -> Bool { return self.copyProtected }
}

enum MediaContent { case message(Message, Void); case webPage }
enum FooterContent { case playback(paused: Bool, seekable: Bool); case fetch }
enum TapAction { case ad(Int) }

struct MediaItem {
    var contentInfo: MediaContent?
    var isSecret = false
    var peerIsCopyProtected = false
    var performAction: (TapAction) -> Void = { _ in }
}

class Footer {
    var content: FooterContent = .playback(paused: false, seekable: true)
    var seekForward: ((Double) -> Void)?
    var seekBackward: ((Double) -> Void)?
}

class GalleryBase {
    let bounds = CGRect(x: 0, y: 0, width: 100, height: 100)
    func contentDoubleTapAction(location: CGPoint) -> Bool { return false }
}

final class Gallery: GalleryBase {
    var item: MediaItem?
    let footerContentNode = Footer()
""" + gesture + """
}

""" + camera_branches + """

enum CameraMode { case files, passport, qrCode, `default`, createSticker, createAvatar, story }
enum Subject {
    case assets(String?, CameraMode)
    case media
""" + camera_subject + """
}

struct Context {
    enum Entry { case inlineCameraCell }
    let flagOn: Bool
    func routesToChatMediaEditorV2(_ entry: Entry) -> Bool { return self.flagOn }
}

struct Controller {
    let subject: Subject
    let context: Context
    let preparedCompletion: Bool? = true
    let opensChatCameraWithHolder = true
}

struct CameraBranchProof {
    let etgHidesAttachmentCameraTile: Bool
    let result: MediaPickerCameraCellBranch
    init(controller: Controller, isIpad: Bool, isSimulator: Bool) {
""" + camera_preference + """
        let cameraCellSubject = controller.subject.cameraCellSubject
""" + camera_branch + """
        self.result = cameraCellBranch
    }
}

let defaults = UserDefaults.standard
let video = Gallery()
let ordinary = Message()
let ordinaryItem = MediaItem(contentInfo: .message(ordinary, ()))
var events: [Double] = []
var adEvents: [Int] = []
video.footerContentNode.seekForward = { events.append($0) }
video.footerContentNode.seekBackward = { events.append(-$0) }
video.item = ordinaryItem

func doubleTap(_ x: Double) -> Bool {
    return video.contentDoubleTapAction(location: CGPoint(x: x, y: 50))
}

for (setting, seconds) in zip(["5", "10", "15", "30"], [5.0, 10.0, 15.0, 30.0]) {
    defaults.set(setting, forKey: MediaPresentationPreference.doubleTapSeekKey)
    events.removeAll()
    precondition(doubleTap(29) && doubleTap(30) && doubleTap(85))
    precondition(events == [-seconds, seconds, seconds])
}
defaults.removeObject(forKey: MediaPresentationPreference.doubleTapSeekKey)
events.removeAll()
precondition(doubleTap(85) && events == [15])
defaults.set("30", forKey: MediaPresentationPreference.doubleTapSeekKey)
let baselineItems = [
    MediaItem(contentInfo: .message(ordinary, ()), isSecret: true),
    MediaItem(contentInfo: .message(ordinary, ()), peerIsCopyProtected: true),
    MediaItem(contentInfo: .message(Message(containsSecretMedia: true), ())),
    MediaItem(contentInfo: .message(Message(copyProtected: true), ())),
    MediaItem(contentInfo: .message(Message(paidContent: true), ())),
    MediaItem(contentInfo: .webPage),
    nil
]
for item in baselineItems {
    video.item = item
    events.removeAll()
    precondition(doubleTap(85) && events == [15])
}
video.item = MediaItem(contentInfo: .message(Message(adAttribute: true), ()), performAction: { e in
    if case let .ad(id) = e { adEvents.append(id) }
})
events.removeAll()
precondition(doubleTap(85) && events.isEmpty && adEvents == [1])
video.item = ordinaryItem
video.footerContentNode.content = .playback(paused: false, seekable: false)
precondition(!doubleTap(85) && events.isEmpty)
video.footerContentNode.content = .fetch
precondition(!doubleTap(85) && events.isEmpty)
defaults.removeObject(forKey: MediaPresentationPreference.doubleTapSeekKey)

for hide in [false, true] {
    defaults.set(hide, forKey: MediaPresentationPreference.hideAttachmentCameraTileKey)
    for flag in [false, true] {
        for ipad in [false, true] {
            for simulator in [false, true] {
                let otherEditorExpected: MediaPickerCameraCellBranch = ipad || simulator ? .none : .editorCamera
                let chatExpected: MediaPickerCameraCellBranch = hide ? .none : (flag ? .chatCamera : .legacyAttachmentCamera)
                let cases: [(Subject, MediaPickerCameraCellBranch)] = [
                    (.assets(nil, .default), chatExpected),
                    (.assets("album", .default), .none),
                    (.assets(nil, .createAvatar), otherEditorExpected),
                    (.assets(nil, .createSticker), otherEditorExpected),
                    (.assets(nil, .files), .none),
                    (.assets(nil, .qrCode), .none),
                    (.assets(nil, .passport), .none),
                    (.assets(nil, .story), .none),
                    (.media, .none),
                ]
                for (subject, expected) in cases {
                    let controller = Controller(subject: subject, context: .init(flagOn: flag))
                    let branch = CameraBranchProof(controller: controller, isIpad: ipad, isSimulator: simulator)
                    precondition(branch.result == expected)
                }
            }
        }
    }
}
defaults.removeObject(forKey: MediaPresentationPreference.hideAttachmentCameraTileKey)
print("PASS: patched gesture (intervals, direction, baseline branches) and 144 camera branch cases")
"""
    with tempfile.TemporaryDirectory(prefix="etg-media-presentation-") as temp:
        temp = Path(temp)
        (temp / "main.swift").write_text(fixture)
        exe = temp / temp.name
        subprocess.run(["swiftc", "-module-cache-path", str(temp / "cache"),
                        str(ios / "ETGKit/Sources/ETGKit/MediaPresentationPreference.swift"),
                        str(temp / "main.swift"), "-o", str(exe)], check=True)
        # Use a unique process/defaults domain and temporary locations, not the host app.
        subprocess.run([str(exe)], cwd=temp, env={"HOME": str(temp), "XDG_CONFIG_HOME": str(temp)}, check=True)


if __name__ == "__main__":
    main()
