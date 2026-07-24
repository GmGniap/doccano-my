"""
sylbreak.py - Syllable segmentation for Myanmar Unicode text
Adapted from Ye Kyaw Thu's sylbreak open-source repository:
https://github.com/ye-kyaw-thu/sylbreak/blob/master/python/sylbreak.py
"""

import re

# Regular expression pattern for Myanmar syllable breaking
MYANMAR_SYLLABLE_PATTERN = re.compile(
    r"((?<=[က-ၝးေြျွှိီုူဲံိံေါ်္ၚ့ဿ၀-၉၊။ၚၛၜၝ])(?![က-ၝးေြျွှိီုူဲံိံေါ်္ၚ့ဿ၀-၉၊။ၚၛၜၝ]))"
)

# Range check for Myanmar Unicode characters (U+1000 - U+109F)
MYANMAR_UNICODE_REGEX = re.compile(r"[\u1000-\u109F\uAA60-\uAA7F\uA9E0-\uA9FF]")


def is_myanmar_text(text: str) -> bool:
    """
    Check if the input string contains Myanmar Unicode script.
    """
    if not text:
        return False
    return bool(MYANMAR_UNICODE_REGEX.search(text))


def segment_myanmar_syllables(text: str, delimiter: str = " ") -> str:
    """
    Segment Myanmar text into syllables separated by a delimiter.
    If non-Myanmar text is passed, returns the original text.
    """
    if not text or not is_myanmar_text(text):
        return text
    return MYANMAR_SYLLABLE_PATTERN.sub(delimiter + r"\1", text)


def get_syllables(text: str) -> list:
    """
    Return a list of syllables from Myanmar text.
    """
    if not text or not is_myanmar_text(text):
        return [text] if text else []
    segmented = MYANMAR_SYLLABLE_PATTERN.sub(r" \1", text)
    return [s for s in segmented.split(" ") if s]
