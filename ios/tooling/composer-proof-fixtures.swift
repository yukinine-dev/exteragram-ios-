// SPDX-License-Identifier: GPL-3.0-or-later
import Foundation

// Deliberately minimal iOS interface doubles, not a simulator or an implementation of UIKit.
enum DispatchQueue {
    static let main = FixtureQueue()
}

final class FixtureQueue {
    var pending: [() -> Void] = []
    func async(_ action: @escaping () -> Void) { self.pending.append(action) }
    func drain() {
        let actions = self.pending
        self.pending.removeAll()
        for action in actions { action() }
    }
}

final class History {
    var etgBeganUserDrag: (() -> Void)?
    var etgIsDraggingHistory = true
}

protocol UITextInput {
    var markedTextRange: Int? { get }
}

struct Composition: UITextInput {
    var markedTextRange: Int?
}

struct Window {
    var responder: Any?
    func findFirstResponder() -> Any? { return self.responder }
}

final class ChatTextInputPanelNode {
    var isFocused = true
}

final class ChatEntityKeyboardInputNode {}
enum InputMode { case text, media, inputButtons, none }

struct Layout {
    var inputHeight: Double? = 300
    var inputHeightIsInteractivellyChanging = false
}

final class DisplayNode {
    var historyNode = History()
    var isInFocus = true
    var view = (window: Optional(Window()), unused: false)
    var dismissedInputByCurrentGesture = false
    var validLayout: (Layout, Bool)? = (Layout(), false)
    var inputPanelNode: Any? = ChatTextInputPanelNode()
    var inputNode: Any? = ChatEntityKeyboardInputNode()
    var inputPanelContainerNode = (stableIsExpanded: false, unused: false)
    var chatPresentationInterfaceState = (
        search: Optional<Int>.none, focusedPollAddOptionMessageId: Optional<Int>.none,
        inputTextPanelState: (mediaRecordingState: Optional<Int>.none, unused: false),
        interfaceState: (selectionState: Optional<Int>.none, unused: false),
        inputMode: InputMode.text
    )
    var dismissals = 0

    func dismissInput() { self.dismissals += 1 }

INSERT_DISMISS_METHOD
}

final class Controller {
    let chatDisplayNode = DisplayNode()
    var isOnScreen = true
    var isNodeLoaded = true

    func install(on historyNode: History) {
INSERT_DRAG_HOOK
    }
}

struct User { var botInfo: Bool? }

enum Peer {
    case user(User), channel
    var id: Int { return 7 }
    var compactDisplayTitle: String { return "Маша🐈" }
    var addressName: String? { return self.isBot ? "helper_bot" : (self.id == 7 ? FixtureMention.handle : nil) }
    var isBot: Bool { if case let .user(user) = self { return user.botInfo != nil }; return false }
}

enum FixtureMention { static var handle: String? = "masha" }
struct ChatTextInputTextMentionAttribute { var peerId: Int }
enum ChatTextInputAttributes { static let textMention = NSAttributedString.Key("mention") }
enum QueryType { case mention }
struct TextInputState {
    var text = NSAttributedString(string: "Hi @ma")
    var query: NSRange? = NSRange(location: 4, length: 2)
    var cursor: Int { self.text.length }

    // A type-only stand-in for the upstream flat-range overloads. Checks the
    // ranges and attributes handed to them; not a test of Telegram's rich editor.
    func replacingFlatRange(_ range: NSRange, with replacement: String) -> Self {
        return self.replacingFlatRange(range, with: NSAttributedString(string: replacement))
    }
    func replacingFlatRange(_ range: NSRange, with replacement: NSAttributedString) -> Self {
        let result = NSMutableAttributedString(attributedString: self.text)
        result.replaceCharacters(in: range, with: replacement)
        return Self(text: result, query: nil)
    }
}

func textInputStateContextQueryRangeAndType(_ state: TextInputState) -> [(NSRange, [QueryType], Bool)] {
    return state.query.map { [($0, [.mention], false)] } ?? []
}

func select(_ peer: Peer, _ textInputState: TextInputState, _ inputMode: InputMode) -> (TextInputState, InputMode) {
INSERT_MENTION_BRANCH
}

func check(_ condition: @autoclosure () -> Bool, _ label: String) {
    precondition(condition(), label)
    print("PASS: \(label)")
}

let defaults = UserDefaults.standard
let hideKey = ComposerPreferences.hideKeyboardOnScrollKey
let commaKey = ComposerPreferences.addCommaAfterMentionKey
defaults.removeObject(forKey: hideKey)
defaults.removeObject(forKey: commaKey)
defer {
    defaults.removeObject(forKey: hideKey)
    defaults.removeObject(forKey: commaKey)
}
let controller = Controller()
let display = controller.chatDisplayNode
let history = display.historyNode
controller.install(on: history)

func drag() {
    history.etgBeganUserDrag?()
    DispatchQueue.main.drain()
}

drag()
check(display.dismissals == 0, "opt-out drag leaves upstream keyboard behavior")
defaults.set(true, forKey: hideKey)
drag()
check(display.dismissals == 1, "opt-in active drag dismisses the focused software keyboard")

history.etgBeganUserDrag?()
display.historyNode = History()
DispatchQueue.main.drain()
display.historyNode = history
check(display.dismissals == 1, "stale topic callback does not close the new composer")

history.etgBeganUserDrag?()
history.etgIsDraggingHistory = false
DispatchQueue.main.drain()
history.etgIsDraggingHistory = true
check(display.dismissals == 1, "ended or cancelled drag does not change focus")

display.view.window?.responder = Composition(markedTextRange: 1)
drag()
display.view.window?.responder = nil
check(display.dismissals == 1, "active IME composition is left alone")

display.chatPresentationInterfaceState.search = 1
drag()
display.chatPresentationInterfaceState.search = nil
display.chatPresentationInterfaceState.focusedPollAddOptionMessageId = 1
drag()
display.chatPresentationInterfaceState.focusedPollAddOptionMessageId = nil
display.chatPresentationInterfaceState.inputTextPanelState.mediaRecordingState = 1
drag()
display.chatPresentationInterfaceState.inputTextPanelState.mediaRecordingState = nil
display.chatPresentationInterfaceState.interfaceState.selectionState = 1
drag()
display.chatPresentationInterfaceState.interfaceState.selectionState = nil
check(display.dismissals == 1, "search, poll entry, recording and selection remain untouched")

display.chatPresentationInterfaceState.inputMode = .inputButtons
drag()
display.chatPresentationInterfaceState.inputMode = .media
display.inputPanelContainerNode.stableIsExpanded = true
drag()
display.inputPanelContainerNode.stableIsExpanded = false
check(display.dismissals == 1, "bot buttons and expanded media panel are not closed")
drag()
check(display.dismissals == 2, "compact emoji/sticker composer is dismissed")

display.chatPresentationInterfaceState.inputMode = .text
display.validLayout?.0.inputHeight = nil
drag()
display.validLayout?.0.inputHeight = 300
display.validLayout?.0.inputHeightIsInteractivellyChanging = true
drag()
display.validLayout?.0.inputHeightIsInteractivellyChanging = false
check(display.dismissals == 2, "hardware keyboard and in-progress interactive dismissal are untouched")

let person = Peer.user(User(botInfo: nil))
let bot = Peer.user(User(botInfo: true))
check(select(person, TextInputState(), .text).0.text.string == "Hi @masha ", "opt-out mention keeps upstream spacing")
defaults.set(true, forKey: commaKey)
check(select(person, TextInputState(), .text).0.text.string == "Hi @masha, ", "explicit person suggestion adds comma")
check(select(.channel, TextInputState(), .text).0.text.string == "Hi @masha, ", "explicit channel suggestion adds comma")
check(select(bot, TextInputState(), .text).0.text.string == "Hi @helper_bot ", "bot suggestion keeps upstream spacing")
FixtureMention.handle = nil
let (fallback, mode) = select(person, TextInputState(), .text)
check(fallback.text.string == "Hi Маша🐈, " && mode == .text, "display-name mention handles Unicode and preserves input mode")
let commaIndex = fallback.cursor - 2
check(fallback.text.attribute(ChatTextInputAttributes.textMention, at: commaIndex - 1, effectiveRange: nil) != nil
      && fallback.text.attribute(ChatTextInputAttributes.textMention, at: commaIndex, effectiveRange: nil) == nil,
      "display-name entity does not include the comma")
check(select(person, TextInputState(query: nil), .text).0.text.string == "Hi @ma", "missing active query preserves the input")
