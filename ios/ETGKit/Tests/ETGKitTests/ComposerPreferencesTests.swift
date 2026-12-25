// SPDX-License-Identifier: GPL-3.0-or-later
import Foundation
import XCTest
@testable import ETGKit

final class ComposerPreferencesTests: XCTestCase {
    func testMissingAndMalformedValuesKeepTelegramBehavior() throws {
        let suite = "etg-composer-tests.\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let preferences = ComposerPreferences(defaults: defaults)
        for value in [nil, "YES", 1, 1.0, ["unexpected"]] as [Any?] {
            defaults.set(value, forKey: ComposerPreferences.hideKeyboardOnScrollKey)
            defaults.set(value, forKey: ComposerPreferences.addCommaAfterMentionKey)
            XCTAssertFalse(preferences.hideKeyboardOnScroll)
            XCTAssertEqual(preferences.mentionSuffix(isBot: false), " ")
            XCTAssertEqual(preferences.mentionSuffix(isBot: true), " ")
        }
    }

    func testExternalWritesAreReadImmediatelyAndIndependently() throws {
        let suite = "etg-composer-tests.\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let preferences = ComposerPreferences(defaults: defaults)
        defaults.set(true, forKey: ComposerPreferences.hideKeyboardOnScrollKey)
        XCTAssertTrue(preferences.hideKeyboardOnScroll)
        XCTAssertEqual(preferences.mentionSuffix(isBot: false), " ")
        defaults.set(true, forKey: ComposerPreferences.addCommaAfterMentionKey)
        XCTAssertEqual(preferences.mentionSuffix(isBot: false), ", ")
        XCTAssertEqual(preferences.mentionSuffix(isBot: true), " ")
        defaults.set(false, forKey: ComposerPreferences.hideKeyboardOnScrollKey)
        defaults.removeObject(forKey: ComposerPreferences.addCommaAfterMentionKey)
        XCTAssertFalse(preferences.hideKeyboardOnScroll)
        XCTAssertEqual(preferences.mentionSuffix(isBot: false), " ")
    }
}
