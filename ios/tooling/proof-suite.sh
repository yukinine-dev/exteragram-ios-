#!/bin/bash
set -euo pipefail
root=$(git rev-parse --show-toplevel)
src="$1"
python3 "$root/ios/tooling/upstream.py" fetch-slice "$src"
for proof in proof-navigation-labels proof-greeting-sticker; do
    python3 "$root/ios/tooling/$proof.py" "$src"
done
python3 "$root/ios/tooling/upstream.py" apply "$src"
if python3 "$root/ios/tooling/upstream.py" apply "$src"; then echo "Unexpected second application"; exit 1; fi
git -C "$src" diff --check
python3 "$root/ios/tooling/camera-font-proof.py" source "$src"
git -C "$src" diff --name-only -z > "$src.changed"
while IFS= read -r -d '' f; do
    case "$f" in *.swift) swiftc -frontend -parse "$src/$f";; esac
done < "$src.changed"
for proof in formatter-proof cache-settings-proof composer-proof media-presentation-proof cache-limits-proof; do
    python3 "$root/ios/tooling/$proof.py" "$src"
done

python3 "$root/ios/tooling/folder-badges-proof.py" --integrated "$src"
