"""Generate matching Nepali speech instructions and an SSML document."""

import re
import unicodedata
import xml.etree.ElementTree as ET

from .voice import split_sentences

PRONUNCIATION = {
    "श्रीकृष्ण": "श्री कृष्ण",
    "पशुपतिनाथ": "पशुपति नाथ",
    "मुक्तिनाथ": "मुक्ति नाथ",
    "महामृत्युञ्जय": "महा मृत्युञ्जय",
}
_NAME = re.compile(
    r"(?<![\u0900-\u0963])(" + "|".join(map(re.escape, PRONUNCIATION)) + r")(?![\u0900-\u0963])"
)


def plan_narration(text: str, *, rate: int = 95, pause_ms: int = 350) -> dict:
    if type(rate) is not int or not 80 <= rate <= 120:
        raise ValueError("Speech rate must be 80–120 percent")
    if type(pause_ms) is not int or not 0 <= pause_ms <= 2000:
        raise ValueError("Pause must be 0–2000 milliseconds")

    root = ET.Element("speak", {
        "version": "1.1", "xmlns": "http://www.w3.org/2001/10/synthesis", "xml:lang": "ne-NP",
    })
    prosody = ET.SubElement(root, "prosody", rate=f"{rate}%")
    phrases = split_sentences(unicodedata.normalize("NFC", text))
    instructions = []
    for index, phrase in enumerate(phrases):
        if not re.search(r"[\u0904-\u0939]", phrase):
            raise ValueError("Each narration phrase must contain Nepali script")
        sentence = ET.SubElement(prosody, "s")
        tail, start = sentence, 0
        for match in _NAME.finditer(phrase):
            preceding = phrase[start:match.start()]
            if tail is sentence:
                tail.text = preceding
            else:
                tail.tail = preceding
            tail = ET.SubElement(sentence, "sub", alias=PRONUNCIATION[match[0]])
            tail.text = match[0]
            start = match.end()
        if tail is sentence:
            sentence.text = phrase
        else:
            tail.tail = phrase[start:]
        pause = pause_ms if index < len(phrases) - 1 else 0
        if pause:
            ET.SubElement(prosody, "break", time=f"{pause}ms")
        instructions.append({
            "text": phrase,
            "spoken": _NAME.sub(lambda match: PRONUNCIATION[match[0]], phrase),
            "pause_ms": pause,
        })
    return {
        "language": "ne-NP", "rate": rate, "phrases": instructions,
        "ssml": ET.tostring(root, encoding="unicode"),
    }
