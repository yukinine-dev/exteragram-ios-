// SPDX-License-Identifier: GPL-3.0-or-later
import CoreFoundation
import Foundation

/// Local composer presentation and draft-editing preferences. Neither option sends a message.
public struct ComposerPreferences {
    public static let hideKeyboardOnScrollKey = "etg.chats.composer.hideKeyboardOnScroll"
    public static let addCommaAfterMentionKey = "etg.chats.composer.addCommaAfterMention"

    private let defaults: UserDefaults

    public init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    public var hideKeyboardOnScroll: Bool {
        return self.isEnabled(Self.hideKeyboardOnScrollKey)
    }

    /// The caller applies the suffix outside the mention's attributed range, only to a draft.
    public func mentionSuffix(isBot: Bool) -> String {
        return !isBot && self.isEnabled(Self.addCommaAfterMentionKey) ? ", " : " "
    }

    private func isEnabled(_ key: String) -> Bool {
        guard let value = self.defaults.object(forKey: key) as? NSNumber,
              CFGetTypeID(value) == CFBooleanGetTypeID() else { return false }
        return value.boolValue
    }
}
