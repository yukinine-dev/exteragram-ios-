// SPDX-License-Identifier: GPL-3.0-or-later
import Foundation
import XCTest
@testable import ETGKit

final class FolderBadgePreferenceTests: XCTestCase {
    private func withDefaults(_ test: (UserDefaults) -> Void) throws {
        let suite = "etg.folder-badges.test.\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        test(defaults)
    }

    func testFreshAndResetRestoreDefaultDisplay() throws {
        try withDefaults { defaults in
            let preference = FolderBadgePreference(defaults: defaults)
            XCTAssertFalse(preference.hidesBadges)
            preference.setHidesBadges(true)
            XCTAssertTrue(FolderBadgePreference(defaults: defaults).hidesBadges)
            preference.reset()
            XCTAssertFalse(preference.hidesBadges)
        }
    }

    func testExistingReaderObservesNativeSettingsWrites() throws {
        try withDefaults { defaults in
            let preference = FolderBadgePreference(defaults: defaults)
            defaults.set(true, forKey: FolderBadgePreference.key)
            XCTAssertTrue(preference.hidesBadges)
            defaults.set(false, forKey: FolderBadgePreference.key)
            XCTAssertFalse(preference.hidesBadges)
        }
    }

    func testNonBooleanDefaultsDoNotHideBadges() throws {
        try withDefaults { defaults in
            let preference = FolderBadgePreference(defaults: defaults)
            let entries: [Any] = [1, "true", "YES", ["unexpected"]]
            for malformed in entries {
                defaults.set(malformed, forKey: FolderBadgePreference.key)
                XCTAssertFalse(preference.hidesBadges, "\(malformed)")
            }
        }
    }

    func testVisualRuleLeavesUpstreamZeroHandlingAndOtherCountsIntact() {
        for (count, hidesBadges, expected) in [(0, false, false), (0, true, false), (1, false, true), (99, false, true), (99, true, false)] {
            XCTAssertEqual(FolderBadgePreference.showsBadge(unreadCount: count, hidesBadges: hidesBadges), expected)
        }
    }
}
