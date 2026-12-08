"""Topic-specific Nepali social captions; validate structure, not theological meaning."""
import re
import unicodedata

HASHTAG = re.compile(r"#[\w\u0900-\u097f]+", re.UNICODE)

def validate_caption(text):
    if not isinstance(text, str) or not 40 <= len(text.strip()) <= 2000:
        raise ValueError("A complete social caption is required")
    body, sep, tags = text.strip().rpartition("\n")
    if not sep or not re.search(r"[\u0900-\u097f]", body):
        raise ValueError("Nepali description and separate hashtag line required")
    if not any(ch.isdigit() for ch in body):
        raise ValueError("Include the specific scripture reference")
    items = tags.split()
    if not 3 <= len(items) <= 6 or any(not HASHTAG.fullmatch(x) for x in items):
        raise ValueError("Use three to six relevant hashtags on the final line")
    if len({unicodedata.normalize("NFC", x).casefold() for x in items}) != len(items):
        raise ValueError("Duplicate hashtags")
    return text.strip()

def build_caption(hook, explanation, reference, cta, hashtags):
    parts = (hook, explanation, reference, cta)
    if any(not isinstance(x, str) or not x.strip() or "#" in x for x in parts):
        raise ValueError("All caption components must be supplied separately")
    return validate_caption("\n".join(x.strip() for x in parts) + "\n\n" + " ".join(hashtags))
