"""Musical keys written the short way Wavi shows them: "A♯m" is A sharp minor, "C" is C major."""

from __future__ import annotations

_NOTES = ("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")
_FLATS = {"D♭": "C♯", "E♭": "D♯", "G♭": "F♯", "A♭": "G♯", "B♭": "A♯"}


def shift_key(key: str, semitones: int) -> str:
    """The key after moving it up or down; "" when the key cannot be read."""
    name = key.strip().replace("#", "♯").replace("b", "♭")
    minor = name.endswith("m")
    note = _FLATS.get(name[:-1] if minor else name, name[:-1] if minor else name)
    if note not in _NOTES:
        return ""
    return _NOTES[(_NOTES.index(note) + semitones) % 12] + ("m" if minor else "")
