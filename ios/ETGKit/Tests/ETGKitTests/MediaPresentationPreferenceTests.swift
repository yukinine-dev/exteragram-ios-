// SPDX-License-Identifier: GPL-3.0-or-later
import Foundation
import XCTest
@testable import ETGKit

final class MediaPresentationPreferenceTests: XCTestCase {
    private var suiteName: String!
    private var defaults: UserDefaults!
    private var preferences: MediaPresentationPreference!

    override func setUpWithError() throws {
        self.suiteName = "ETGKit.MediaPresentationPreferenceTests.\(UUID().uuidString)"
        self.defaults = try XCTUnwrap(UserDefaults(suiteName: self.suiteName))
        self.preferences = MediaPresentationPreference(defaults: self.defaults)
    }

    override func tearDown() {
        self.defaults?.removePersistentDomain(forName: self.suiteName)
    }

    func testMissingAndResetUseTelegramDefaults() {
        XCTAssertEqual(self.preferences.galleryDoubleTapSeek.seconds, 15)
        XCTAssertFalse(self.preferences.hidesAttachmentCameraTile)
        self.defaults.set("30", forKey: MediaPresentationPreference.doubleTapSeekKey)
        self.defaults.set(true, forKey: MediaPresentationPreference.hideAttachmentCameraTileKey)
        XCTAssertEqual(self.preferences.galleryDoubleTapSeek.seconds, 30)
        XCTAssertTrue(self.preferences.shouldHideCameraTile(isChatAttachmentGallery: true))
        self.defaults.removeObject(forKey: MediaPresentationPreference.doubleTapSeekKey)
        self.defaults.removeObject(forKey: MediaPresentationPreference.hideAttachmentCameraTileKey)
        XCTAssertEqual(self.preferences.galleryDoubleTapSeek.seconds, 15)
        XCTAssertFalse(self.preferences.shouldHideCameraTile(isChatAttachmentGallery: true))
    }

    func testAllFourAndroidIntervalsUseExplicitSeconds() {
        XCTAssertEqual(GalleryDoubleTapSeek.allCases.map(\.seconds), [5, 10, 15, 30])
        for (setting, seconds) in zip(["5", "10", "15", "30"], [5.0, 10.0, 15.0, 30.0]) {
            self.defaults.set(setting, forKey: MediaPresentationPreference.doubleTapSeekKey)
            XCTAssertEqual(self.preferences.galleryDoubleTapSeek.seconds, seconds)
            let newReader = MediaPresentationPreference(defaults: UserDefaults(suiteName: self.suiteName)!)
            XCTAssertEqual(newReader.galleryDoubleTapSeek.seconds, seconds)
        }
    }

    func testMalformedPreferencesUseTelegramDefaults() {
        for value: Any in ["1", "30 ", "0", "300", 5, 5.0, false, ["5"]] {
            self.defaults.set(value, forKey: MediaPresentationPreference.doubleTapSeekKey)
            XCTAssertEqual(self.preferences.galleryDoubleTapSeek.seconds, 15, "\(value)")
        }
        for value: Any in ["true", 1, 1.0, [true]] {
            self.defaults.set(value, forKey: MediaPresentationPreference.hideAttachmentCameraTileKey)
            XCTAssertFalse(self.preferences.hidesAttachmentCameraTile, "\(value)")
        }
    }

    func testOnlyChatAttachmentGalleryHidesCameraTile() {
        self.defaults.set(true, forKey: MediaPresentationPreference.hideAttachmentCameraTileKey)
        XCTAssertTrue(self.preferences.shouldHideCameraTile(isChatAttachmentGallery: true))
        XCTAssertFalse(self.preferences.shouldHideCameraTile(isChatAttachmentGallery: false))
        self.defaults.set(false, forKey: MediaPresentationPreference.hideAttachmentCameraTileKey)
        XCTAssertFalse(self.preferences.shouldHideCameraTile(isChatAttachmentGallery: true))
    }
}
