"""Real crypto/HTTP tests with fake inference; no private recordings or weights."""
import base64
import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock

from nacl.exceptions import CryptoError
from nacl.secret import SecretBox
from src.private_voice_vault import private_root, new_private_file, secret_file, backup, restore
from src.private_voice_host import make_server, HeldRuntime, verify_snapshot
from src.owner_voice_policy import OwnerVoiceUnavailable


class PrivateVoiceInfrastructureTests(unittest.TestCase):
    def test_private_permissions_and_repository_rejection(self):
        with self.assertRaises(ValueError):
            private_root(Path(__file__).resolve().parents[1] / "private-test")
        with tempfile.TemporaryDirectory() as folder:
            root = private_root(Path(folder) / "vault")
            self.assertEqual(root.stat().st_mode & 0o777, 0o700)
            secret_file(root / "auth.token", 32)
            self.assertEqual((root / "auth.token").stat().st_mode & 0o777, 0o600)

    def test_backup_restore_is_encrypted_exact_and_non_overwriting(self):
        with tempfile.TemporaryDirectory() as folder:
            root = private_root(Path(folder) / "vault")
            original = b"private-owner-reference-not-real-audio"
            new_private_file(root / "references/ref.wav", original)
            archive, key = root / "backups/test.vault", root / "backup.key"
            report = backup(root, archive, key)
            self.assertEqual(report["files"], 1)
            self.assertNotIn(original, archive.read_bytes())
            destination = Path(folder) / "restored"
            restore(archive, key, destination)
            self.assertEqual((destination / "references/ref.wav").read_bytes(), original)
            with self.assertRaises(ValueError):
                restore(archive, key, destination)

    def test_tampered_backup_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = private_root(Path(folder) / "vault")
            new_private_file(root / "references/ref.wav", b"reference")
            archive, key = root / "backups/test.vault", root / "backup.key"
            backup(root, archive, key)
            data = bytearray(archive.read_bytes()); data[-1] ^= 1; archive.write_bytes(data)
            with self.assertRaises(CryptoError):
                restore(archive, key, Path(folder) / "restored")

    def test_authenticated_but_malicious_archive_cannot_escape(self):
        with tempfile.TemporaryDirectory() as folder:
            root = private_root(Path(folder) / "vault")
            key = root / "backup.key"
            row = {"name": "references/../../escaped", "data": base64.b64encode(b"x").decode(),
                   "sha256": hashlib.sha256(b"x").hexdigest()}
            payload = json.dumps({"version": 1, "files": [row]}).encode()
            archive = root / "backups/malicious.vault"
            new_private_file(archive, SecretBox(secret_file(key, 32)).encrypt(payload))
            with self.assertRaises(ValueError):
                restore(archive, key, Path(folder) / "restored")
            self.assertFalse((Path(folder) / "escaped").exists())

    def test_secrets_and_references_cannot_be_symlinks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = private_root(Path(folder) / "vault")
            target = Path(folder) / "target"; target.write_bytes(b"x" * 32)
            (root / "auth.token").symlink_to(target)
            with self.assertRaises(ValueError):
                secret_file(root / "auth.token", 32)
            (root / "references/ref.wav").symlink_to(target)
            with self.assertRaises(ValueError):
                backup(root, root / "backups/test.vault", root / "backup.key")

    def test_snapshot_rejects_changed_weight_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.safetensors"; path.write_bytes(b"correct")
            qualification = {"volt": {"files": {path.name: {
                "sha256": "pointer-not-used", "bytes": 1, "lfs_bytes": 7,
                "lfs_oid": hashlib.sha256(b"correct").hexdigest()}}}}
            self.assertEqual(len(verify_snapshot(folder, qualification)), 1)
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verify_snapshot(folder, qualification)

    def test_missing_owner_reference_stops_before_loading(self):
        with tempfile.TemporaryDirectory() as folder:
            runtime = HeldRuntime(Path(folder) / "vault", {})
            runtime.load = Mock()
            with self.assertRaises(OwnerVoiceUnavailable):
                runtime.benchmark("nepali", "नमस्ते।")
            runtime.load.assert_not_called()

    def test_changed_registered_reference_stops_before_loading(self):
        with tempfile.TemporaryDirectory() as folder:
            runtime = HeldRuntime(Path(folder) / "vault", {})
            reference = runtime.root / "references/nepali-benchmark.wav"
            new_private_file(reference, b"owner reference")
            registry = {"nepali": {"status": "held_owner_reference",
                        "sha256": hashlib.sha256(reference.read_bytes()).hexdigest()}}
            new_private_file(runtime.root / "profiles/benchmark-references.json", json.dumps(registry).encode())
            reference.write_bytes(b"substituted reference")
            runtime.load = Mock()
            with self.assertRaises(OwnerVoiceUnavailable):
                runtime.benchmark("nepali", "नमस्ते।")
            runtime.load.assert_not_called()

    def test_network_binding_authentication_and_request_allowlist(self):
        with tempfile.TemporaryDirectory() as folder:
            root = private_root(Path(folder) / "vault")
            runtime = Mock(); runtime.model = None
            runtime.benchmark.return_value = {"status": "HELD", "release_approved": False}
            with self.assertRaises(ValueError):
                make_server(root, runtime, host="0.0.0.0", port=0)
            server = make_server(root, runtime, port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            token = (root / "auth.token").read_bytes().hex()
            def request(method, path, body=None, authorized=True):
                connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                headers = {"Authorization": "Bearer " + token} if authorized else {}
                connection.request(method, path, body=body, headers=headers)
                response = connection.getresponse(); result = response.status, json.loads(response.read())
                connection.close(); return result
            try:
                self.assertEqual(request("GET", "/health", authorized=False)[0], 401)
                status, health = request("GET", "/health")
                self.assertEqual(status, 200); self.assertFalse(health["release_approved"])
                self.assertEqual(request("POST", "/benchmark", json.dumps({"language": "nepali", "text": "hello", "ref_audio": "https://outside"}))[0], 400)
                runtime.benchmark.assert_not_called()
                self.assertEqual(request("POST", "/benchmark", json.dumps({"language": "nepali", "text": "hello"}))[0], 200)
                self.assertEqual(request("POST", "/publish", "{}")[0], 404)
            finally:
                server.shutdown(); server.server_close(); thread.join(timeout=5)
