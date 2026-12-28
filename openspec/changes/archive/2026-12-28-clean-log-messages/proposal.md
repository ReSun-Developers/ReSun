# Text from mods, maps and missions in log messages (#722)

## Why

Messages quote ids, keys and values from files that anybody can write. Control characters in them could delete lines in a terminal or start a false one, and a very long text could hide everything else. Only `ModLoader` cleaned its messages.

## What Changes

- The cleaning of `ModLoader` moves to `LogText.clean()`, which also limits the length.
- Every message that can quote text of a mod, a map or a mission goes through it, where it is printed. The ids and values that the game uses stay as they are.

## Impact

- Code: new `LogText.gd`; the calls of `push_warning`, `push_error` and `print` that name such text.
