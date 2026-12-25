// SPDX-License-Identifier: GPL-3.0-or-later
import CoreFoundation
import Foundation

/// Skip interval for the gallery's existing double-tap gesture, not for the on-screen seek buttons.
public enum GalleryDoubleTapSeek: String, CaseIterable {
    case five = "5"
    case ten = "10"
    case fifteen = "15"
    case thirty = "30"

    public var seconds: Double {
        switch self {
        case .five: return 5
        case .ten: return 10
        case .fifteen: return 15
        case .thirty: return 30
        }
    }
}

/// Device-local presentation settings. They do not change sharing, access or playback permissions.
public struct MediaPresentationPreference {
    public static let doubleTapSeekKey = "etg.media.gallery.doubleTapSeek"
    public static let hideAttachmentCameraTileKey = "etg.media.attachment.hideCameraTile"

    private let defaults: UserDefaults

    public init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    public var galleryDoubleTapSeek: GalleryDoubleTapSeek {
        guard let raw = self.defaults.object(forKey: Self.doubleTapSeekKey) as? String,
              let step = GalleryDoubleTapSeek(rawValue: raw) else { return .fifteen }
        return step
    }

    public var hidesAttachmentCameraTile: Bool {
        guard let value = self.defaults.object(forKey: Self.hideAttachmentCameraTileKey) as? NSNumber,
              CFGetTypeID(value) == CFBooleanGetTypeID() else { return false }
        return value.boolValue
    }

    public func shouldHideCameraTile(isChatAttachmentGallery: Bool) -> Bool {
        return isChatAttachmentGallery && self.hidesAttachmentCameraTile
    }
}
