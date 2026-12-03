"""Exercise authenticated recovery and restart state without real owner data."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from src.cloud_voice_worker import recover_references, run
from src.private_voice_vault import backup, new_private_file, private_root


class CloudVoiceWorkerTests(unittest.TestCase):
    def fixture(self, folder):
        source = private_root(Path(folder) / "source")
        new_private_file(source / "references/owner.wav", b"synthetic test reference")
        new_private_file(source / "profiles/config.json", b"{}")
        archive, key = source / "backups/test.vault", source / "backup.key"
        backup(source, archive, key)
        root = private_root(Path(folder) / "worker")
        model = root / "model"; model.mkdir(mode=0o700)
        (model / "weights").write_bytes(b"test weights")
        qualification = {"volt": {"files": {"weights": {
            "bytes": 12, "sha256": hashlib.sha256(b"test weights").hexdigest()}}}}
        return root, archive, key, qualification

    def test_cold_restore_and_restart_preserve_authenticated_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root, archive, key, qualification = self.fixture(folder)
            first = run(root, archive, key, qualification, smoke=False)
            self.assertEqual(first["recovery"]["restored_files"], 2)
            second = run(root, archive, key, qualification, smoke=False)
            self.assertEqual(second["previous_run_id"], first["run_id"])
            self.assertEqual(second["recovery"]["validated_cached_files"], 2)
            self.assertEqual((root / "worker-state.json").stat().st_mode & 0o777, 0o600)
            self.assertFalse(second["release_approved"])

    def test_changed_cached_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root, archive, key, _ = self.fixture(folder)
            recover_references(root, archive, key)
            (root / "references/owner.wav").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                recover_references(root, archive, key)

    def test_changed_weights_stop_before_runtime(self):
        with tempfile.TemporaryDirectory() as folder:
            root, archive, key, qualification = self.fixture(folder)
            (root / "model/weights").write_bytes(b"changed")
            def forbidden(*args):
                self.fail("Runtime must not load modified weights")
            with self.assertRaises(ValueError):
                run(root, archive, key, qualification, runtime_factory=forbidden)

    def test_smoke_cannot_approve_production(self):
        with tempfile.TemporaryDirectory() as folder:
            root, archive, key, qualification = self.fixture(folder)
            class UnsafeRuntime:
                def __init__(self, *args):
                    pass
                def benchmark(self, *args):
                    return {"status": "HELD", "release_approved": True}
            with self.assertRaises(ValueError):
                run(root, archive, key, qualification, runtime_factory=UnsafeRuntime)
            self.assertFalse((root / "worker-state.json").exists())
