// SPDX-License-Identifier: GPL-3.0-or-later
import CoreFoundation
import Foundation

/// Controls only the visual unread badges in Telegram's folder tabs.
/// Read state and counts used by VoiceOver or elsewhere are not modified.
public struct FolderBadgePreference {
    public static let key = "etg.appearance.chatFolders.hideUnreadBadges"
    private let defaults: UserDefaults

    public init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    /// Missing and non-boolean values keep Telegram's usual badge behavior.
    public var hidesBadges: Bool {
        guard let value = defaults.object(forKey: Self.key) as? NSNumber,
              CFGetTypeID(value) == CFBooleanGetTypeID() else { return false }
        return value.boolValue
    }

    /// Visual-only rule. Pass the original unread count separately to VoiceOver.
    public static func showsBadge(unreadCount: Int, hidesBadges: Bool) -> Bool {
        !hidesBadges && unreadCount != 0
    }

    public func setHidesBadges(_ hidesBadges: Bool) {
        defaults.set(hidesBadges, forKey: Self.key)
    }

    public func reset() {
        defaults.removeObject(forKey: Self.key)
    }
}
