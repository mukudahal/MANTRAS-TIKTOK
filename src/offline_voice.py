"""Run the pinned Nepali VITS voice on local CPU with no inference service."""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from .chant_gate import sha256_file
from .narration_plan import plan_narration

VITS_REVISION = "2e561ba58618d021b5b8323d3765880f7e0ecfdb"
MODEL_SHA256 = "2eddfa14bcc4f4b4780d525da0a5233dd76957d5e09f36312952112f533e57b4"
CONFIG_SHA256 = "1bd6939f412afcf249618c1bb80064043a0f46691f088828a09ee408b0a6a1be"
SYMBOLS = (
    "_ !(),.:;?"
    "ँंःअआइईउऊऋएऐओऔकखगघङचछजझञटठडढणतथदधन"
    "पफबभमयरलवशषसहािीुूृेैोौ्ॠ\u200c\u200d"
)
SYMBOL_IDS = {symbol: index for index, symbol in enumerate(SYMBOLS)}
PUNCTUATION = str.maketrans({char: " " for char in "!?.,।॥“”‘’\"'()—–-:;"})
DIGITS = "०१२३४५६७८९"
DIGIT_WORDS = ("शून्य", "एक", "दुई", "तीन", "चार", "पाँच", "छ", "सात", "आठ", "नौ")


def encode_phrase(text: str) -> list[int]:
    """Reject dropped characters and insert the model's trained blank tokens."""
    text = text.translate(PUNCTUATION)
    if re.search(r"[०-९]{2,}|[0-9]", text):
        raise ValueError("Spell numbers in Nepali words")
    text = " ".join(text.translate(str.maketrans(dict(zip(DIGITS, DIGIT_WORDS)))).split())
    unsupported = sorted(set(text) - (SYMBOL_IDS.keys() - {"_"}))
    if unsupported:
        raise ValueError(f"Unsupported Nepali characters: {''.join(unsupported)}")
    if not text:
        raise ValueError("Empty Nepali phrase")
    ids = [0]
    for char in text:
        ids.extend((SYMBOL_IDS[char], 0))
    return ids


def _load_voice(repo: Path, model_dir: Path):
    repo = repo.resolve()
    revision = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if revision != VITS_REVISION:
        raise ValueError("Unexpected upstream VITS revision")
    subprocess.run(["git", "-C", str(repo), "diff", "--quiet", "HEAD"], check=True)
    weights = model_dir / "G_100000.pth"
    config_path = model_dir / "nepali_base.json"
    if sha256_file(weights) != MODEL_SHA256 or sha256_file(config_path) != CONFIG_SHA256:
        raise ValueError("Nepali voice model or config failed SHA-256 verification")
    sys.path.insert(0, str(repo))
    import torch
    from models import SynthesizerTrn

    torch.set_num_threads(min(4, os.cpu_count() or 1))
    torch.manual_seed(314)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    data = config["data"]
    network = SynthesizerTrn(
        len(SYMBOLS), data["filter_length"] // 2 + 1,
        config["train"]["segment_size"] // data["hop_length"], **config["model"]
    )
    checkpoint = torch.load(weights, map_location="cpu", weights_only=True)
    network.load_state_dict(checkpoint["model"], strict=True)
    return network.eval(), int(data["sampling_rate"])


def render_narration(plan, vits_repo: Path, model_dir: Path, output: Path) -> float:
    if output.suffix.lower() != ".wav":
        raise ValueError("Offline narration output must use a .wav path")
    from .owner_voice_policy import block_unverified_voice
    block_unverified_voice("generic offline VITS narrator")
    tokens = [encode_phrase(phrase["spoken"]) for phrase in plan["phrases"]]
    network, sample_rate = _load_voice(vits_repo, model_dir)
    import numpy as np
    import torch

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        draft = Path(temp) / "narration.wav"
        with wave.open(str(draft), "wb") as wav, torch.inference_mode():
            wav.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
            for ids, phrase in zip(tokens, plan["phrases"], strict=True):
                audio = network.infer(
                    torch.LongTensor([ids]), torch.LongTensor([len(ids)]),
                    noise_scale=0.55, noise_scale_w=0.6, length_scale=100 / plan["rate"],
                )[0][0, 0].cpu().numpy()
                if not audio.size or not np.isfinite(audio).all() or np.max(np.abs(audio)) < 0.001:
                    raise ValueError("Voice model returned invalid or silent audio")
                wav.writeframes((np.clip(audio, -1.0, 1.0) * 32767).astype("<i2").tobytes())
                silence = math.floor(sample_rate * phrase["pause_ms"] / 1000)
                wav.writeframes(bytes(2 * silence))
            duration = wav.tell() / sample_rate
        draft.replace(output)
    return duration


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--vits-repo", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ssml", type=Path)
    parser.add_argument("--rate", type=int, default=95)
    parser.add_argument("--pause-ms", type=int, default=350)
    args = parser.parse_args(argv)
    plan = plan_narration(args.script.read_text(encoding="utf-8"), rate=args.rate, pause_ms=args.pause_ms)
    seconds = render_narration(plan, args.vits_repo, args.model_dir, args.output)
    if args.ssml:
        args.ssml.parent.mkdir(parents=True, exist_ok=True)
        args.ssml.write_text(plan["ssml"] + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "seconds": seconds, "voices": 1}))


if __name__ == "__main__":
    main()
