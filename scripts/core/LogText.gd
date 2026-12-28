class_name LogText
extends RefCounted

## LogText — makes a message safe to print when it quotes text that somebody else has written:
## ids, keys, names and paths of mods, maps and missions. Only for messages, the game itself
## uses the text as it is.

## A longer message loses its middle. The source is at its start and the reason at its end.
const MAX_LENGTH: int = 1000
const GAP: String = " … "

## Control characters, which a terminal obeys, and marks that are not visible, such as those
## that turn the direction of the text.
static var _control: RegEx = RegEx.create_from_string("[\\p{Cc}\\p{Cf}\\p{Zl}\\p{Zp}]")


## `message` in one line of at most MAX_LENGTH characters.
static func clean(message: String) -> String:
    if message.length() > MAX_LENGTH:
        var end := MAX_LENGTH / 3
        message = message.left(MAX_LENGTH - GAP.length() - end) + GAP + message.right(end)
    return _control.sub(message, "?", true)
