"""Loopback-only authenticated, HELD voice benchmarking. Never publishing."""
import argparse
from contextlib import contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import secrets
import socket
import time
import uuid

from .private_voice_vault import private_root, secret_file

LANGUAGES = {"nepali", "sanskrit"}


@contextmanager
def offline_python_connections():
    """Additional Python socket guard; not an OS network namespace."""
    old = socket.socket.connect, socket.socket.connect_ex, socket.create_connection
    def denied(*args, **kwargs):
        raise RuntimeError("Network disabled during private inference")
    socket.socket.connect = socket.socket.connect_ex = socket.create_connection = denied
    try:
        yield
    finally:
        socket.socket.connect, socket.socket.connect_ex, socket.create_connection = old


def verify_snapshot(model_path, qualification):
    model_path = Path(model_path).resolve()
    rows = []
    for name, expected in qualification["volt"]["files"].items():
        path = model_path / name
        if not path.resolve().is_relative_to(model_path) or path.is_symlink():
            raise ValueError("Model artifact escapes snapshot")
        digest = expected.get("lfs_oid", expected["sha256"])
        length = expected.get("lfs_bytes", expected["bytes"])
        if not path.is_file() or path.stat().st_size != length:
            raise ValueError("Missing or incorrect model artifact: " + name)
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != digest:
            raise ValueError("Model checksum mismatch: " + name)
        rows.append({"file": name, "bytes": length, "sha256": actual})
    return rows


class HeldRuntime:
    def __init__(self, root, qualification):
        self.root = private_root(root)
        self.model = None
        self.qualification = qualification

    def load(self):
        if self.model is not None:
            return
        verify_snapshot(self.root / "model", self.qualification)
        os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          HF_HUB_DISABLE_TELEMETRY="1", TOKENIZERS_PARALLELISM="false")
        with offline_python_connections():
            import torch
            from qwen_tts import Qwen3TTSModel
            torch.set_num_threads(4)
            self.model = Qwen3TTSModel.from_pretrained(
                str(self.root / "model"), local_files_only=True, device_map="cpu",
                dtype=torch.bfloat16, attn_implementation="eager")
        if not LANGUAGES.issubset(set(self.model.get_supported_languages())):
            self.model = None
            raise ValueError("Both target languages must be supported")

    def benchmark(self, language, text):
        from .owner_voice_policy import require_owner_clone_enabled
        require_owner_clone_enabled()
        if language not in LANGUAGES or not isinstance(text, str) or not 1 <= len(text.strip()) <= 300:
            raise ValueError("Explicit target language and 1–300 characters required")
        reference = self.root / "references" / (language + "-benchmark.wav")
        if reference.is_symlink() or not reference.is_file() or reference.stat().st_mode & 0o077:
            raise ValueError("Private owner benchmark reference required; no fallback")
        registry = self.root / "profiles" / "benchmark-references.json"
        if registry.is_symlink() or not registry.is_file() or registry.stat().st_mode & 0o077:
            raise ValueError("Private owner reference registration required")
        registration = json.loads(registry.read_text())[language]
        if (registration.get("status") != "held_owner_reference"
                or hashlib.sha256(reference.read_bytes()).hexdigest() != registration.get("sha256")):
            raise ValueError("Private owner reference changed")
        self.load()
        import torch
        import soundfile as sf
        started = time.monotonic()
        with offline_python_connections(), torch.inference_mode():
            torch.manual_seed(314)
            wavs, rate = self.model.generate_voice_clone(
                text=text, language=language, ref_audio=str(reference),
                x_vector_only_mode=True, max_new_tokens=64, do_sample=False)
        import numpy as np
        if not wavs or not len(wavs[0]) or not np.isfinite(wavs[0]).all():
            raise ValueError("Invalid benchmark audio")
        name = uuid.uuid4().hex + ".wav"
        output = self.root / "held-output" / name
        with output.open("xb") as stream:
            output.chmod(0o600)
            sf.write(stream, wavs[0], rate, format="WAV")
        return {"status": "HELD", "private_output_id": name,
                "audio_seconds": len(wavs[0]) / rate,
                "generation_seconds": time.monotonic() - started,
                "max_new_tokens": 64, "benchmark_only": True,
                "owner_voice_validated": False, "release_approved": False}


def make_server(root, runtime, host="127.0.0.1", port=3901):
    if host != "127.0.0.1":
        raise ValueError("Private voice host must bind only to 127.0.0.1")
    root = private_root(root)
    token = secret_file(root / "auth.token", 32).hex()

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(30)

        def log_message(self, *args):
            pass  # Never log headers, submitted text, references or output paths.

        def reply(self, code, result):
            body = json.dumps(result).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def authorized(self):
            if not secrets.compare_digest(self.headers.get("Authorization", "").encode("utf-8"), ("Bearer " + token).encode()):
                self.reply(401, {"error": "unauthorized"})
                return False
            return True

        def do_GET(self):
            if self.authorized():
                self.reply(200 if self.path == "/health" else 404,
                           {"status": "held_private_benchmark", "model_loaded": runtime.model is not None,
                            "release_approved": False} if self.path == "/health" else {"error": "not_found"})

        def do_POST(self):
            if not self.authorized():
                return
            if self.path != "/benchmark":
                self.reply(404, {"error": "not_found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 1 <= length <= 4096:
                    self.reply(413, {"error": "bounded_json_required"})
                    return
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict) or set(data) != {"language", "text"}:
                    raise ValueError("Only language and text are accepted")
                result = runtime.benchmark(data["language"], data["text"])
                self.reply(200, result)
            except (ValueError, TypeError, UnicodeError):
                self.reply(400, {"error": "invalid_benchmark_request"})
            except Exception:
                self.reply(503, {"error": "private_inference_unavailable", "release_approved": False})

    server = HTTPServer((host, port), Handler)
    server.timeout = 1
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--port", type=int, default=3901)
    args = parser.parse_args()
    qualification = json.loads((Path(__file__).resolve().parents[1] / "data/voice_model_qualification.json").read_text())
    runtime = HeldRuntime(args.root, qualification)
    make_server(args.root, runtime, port=args.port).serve_forever()


if __name__ == "__main__":
    main()
