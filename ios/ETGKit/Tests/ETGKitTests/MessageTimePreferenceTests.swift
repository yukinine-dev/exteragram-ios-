// SPDX-License-Identifier: GPL-3.0-or-later
import Foundation
import XCTest
@testable import ETGKit

final class MessageTimePreferenceTests: XCTestCase {
    private func isolated(_ test: (UserDefaults, String) throws -> Void) throws {
        let suite = "org.example.etg.tests." + UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        try test(defaults, suite)
    }

    func testFreshDomainUsesUsualMinutePrecisionWithoutWriting() throws {
        try isolated { defaults, _ in
            XCTAssertFalse(MessageTimePreference(defaults: defaults).showsSeconds)
            XCTAssertNil(defaults.object(forKey: MessageTimePreference.key))
        }
    }

    func testWritesOnlyNamespacedBooleanAndCanSwitchBack() throws {
        try isolated { defaults, _ in
            let pref = MessageTimePreference(defaults: defaults)
            defaults.set("keep", forKey: "unrelated")
            pref.setShowsSeconds(true)
            XCTAssertTrue(pref.showsSeconds)
            pref.setShowsSeconds(false)
            XCTAssertFalse(pref.showsSeconds)
            XCTAssertEqual(defaults.string(forKey: "unrelated"), "keep")
        }
    }

    func testIndependentReaderSeesSavedChoice() throws {
        try isolated { defaults, suite in
            MessageTimePreference(defaults: defaults).setShowsSeconds(true)
            let reopened = try XCTUnwrap(UserDefaults(suiteName: suite))
            XCTAssertTrue(MessageTimePreference(defaults: reopened).showsSeconds)
        }
    }

    func testExternalSettingsWriteIsObserved() throws {
        try isolated { defaults, _ in
            let pref = MessageTimePreference(defaults: defaults)
            // Mimic the OS Settings bundle, not this module's setter.
            defaults.set(true, forKey: "etg.appearance.messageTime.showSeconds")
            XCTAssertTrue(pref.showsSeconds)
            defaults.set(false, forKey: "etg.appearance.messageTime.showSeconds")
            XCTAssertFalse(pref.showsSeconds)
        }
    }

    func testMalformedDefaultsDoNotOptInOrGetOverwritten() throws {
        try isolated { defaults, _ in
            for value: Any in ["YES" as Any, NSNumber(value: Int32(99)), Data([1]), ["true"]] {
                defaults.set(value, forKey: MessageTimePreference.key)
                XCTAssertFalse(MessageTimePreference(defaults: defaults).showsSeconds, "Unexpectedly accepted \(type(of: value))")
                XCTAssertNotNil(defaults.object(forKey: MessageTimePreference.key))
            }
        }
    }

    func testResetLeavesOtherDataAndOtherSuitesAlone() throws {
        try isolated { first, _ in
            try isolated { second, _ in
                let a = MessageTimePreference(defaults: first)
                let b = MessageTimePreference(defaults: second)
                first.set(42, forKey: "unrelated")
                a.setShowsSeconds(true)
                XCTAssertFalse(b.showsSeconds)
                b.setShowsSeconds(true)
                a.reset()
                XCTAssertFalse(a.showsSeconds)
                XCTAssertTrue(b.showsSeconds)
                XCTAssertNil(first.object(forKey: MessageTimePreference.key))
                XCTAssertEqual(first.integer(forKey: "unrelated"), 42)
            }
        }
    }
}
