// SPDX-License-Identifier: GPL-3.0-or-later
import CoreFoundation
import Foundation

/// Device-local display preference. Does not read accounts, messages or server state.
/// The iOS Settings bundle writes the same boolean to the host app's defaults.
public struct MessageTimePreference {
    public static let key = "etg.appearance.messageTime.showSeconds"
    private let defaults: UserDefaults

    public init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    /// Missing and non-boolean values keep Telegram's usual minute precision.
    /// UserDefaults.bool(forKey:) would silently accept strings and integers.
    public var showsSeconds: Bool {
        guard let value = defaults.object(forKey: Self.key) as? NSNumber,
              CFGetTypeID(value) == CFBooleanGetTypeID() else { return false }
        return value.boolValue
    }

    public func setShowsSeconds(_ enabled: Bool) {
        defaults.set(enabled, forKey: Self.key)
    }

    public func reset() {
        defaults.removeObject(forKey: Self.key)
    }
}
