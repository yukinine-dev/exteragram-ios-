#!/usr/bin/env python3
"""Exercise the actual patched gesture and mention branches with synthetic Swift fixtures."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap

IOS = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).with_name("composer-proof-fixtures.swift")


def extract(text, start, end):
    if text.count(start) != 1:
        raise ValueError(f"Expected exactly one source marker: {start}")
    body, separator, _ = text.split(start, 1)[1].partition(end)
    if not separator:
        raise ValueError(f"Missing closing source marker: {end}")
    return body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("telegram_checkout", type=Path)
    args = parser.parse_args()
    sources = args.telegram_checkout / "submodules/TelegramUI/Sources"

    history = (sources / "ChatHistoryListNode.swift").read_text()
    interactive = extract(history, "self.beganInteractiveDragging = ", "self.endedInteractiveDragging = ")
    if history.count("self.etgBeganUserDrag?()") != 1 or "self.etgBeganUserDrag?()" not in interactive:
        raise ValueError("The ETG history callback must occur only at interactive drag start")
    if "var etgIsDraggingHistory: Bool { return self.isDraggingForOverscrollAction }" not in history:
        raise ValueError("The deferred gesture callback must check real drag lifetime")

    load = (sources / "Chat/ChatControllerLoadDisplayNode.swift").read_text()
    install = "        historyNode.etgBeganUserDrag = "
    drag = install + extract(load, install, "        historyNode.didScrollWithOffset")
    node = (sources / "ChatControllerNode.swift").read_text()
    dismissal = "    func etgDismissComposerAfterHistoryDrag()"
    dismiss = dismissal + extract(node, dismissal, "    func dismissTextInput()")

    mention = (sources / "MentionChatInputContextPanelNode.swift").read_text()
    mention_input = "                        interfaceInteraction.updateTextInputStateAndMode { textInputState, inputMode in\n"
    select = extract(mention, mention_input, "\n                        }\n                    case .search:")
    if "interfaceInteraction.beginMessageSearch(.member(peer._asPeer()), \"\")" not in mention:
        raise ValueError("Expected the independent, unchanged search action")

    fixture = FIXTURES.read_text()
    for marker, body in {"INSERT_DRAG_HOOK": drag, "INSERT_DISMISS_METHOD": dismiss, "INSERT_MENTION_BRANCH": select}.items():
        if fixture.count(marker) != 1:
            raise ValueError(f"Unexpected fixture marker: {marker}")
        fixture = fixture.replace(marker, textwrap.indent(textwrap.dedent(body), "    "))
    pref = IOS / "ETGKit/Sources/ETGKit/ComposerPreferences.swift"
    with tempfile.TemporaryDirectory(prefix="etg-composer-proof-") as directory:
        path = Path(directory)
        main_file = path / "main.swift"
        main_file.write_text(fixture)
        executable = path / path.name
        subprocess.run(["swiftc", "-module-cache-path", str(path / "module-cache"), "-o", str(executable), str(pref), str(main_file)], check=True)
        # Isolate test defaults from the desktop user's preferences.
        env = dict(os.environ, HOME=directory, XDG_CONFIG_HOME=directory)
        subprocess.run([str(executable)], check=True, env=env)


if __name__ == "__main__":
    main()
