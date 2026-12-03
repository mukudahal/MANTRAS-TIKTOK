"""Private local voice storage and authenticated-encryption backup; no providers."""
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath

MAX_BACKUP_BYTES = 32 * 1024 * 1024


def private_root(path):
    path = Path(path).expanduser()
    if path.is_symlink():
        raise ValueError("Private root cannot be a symlink")
    path = path.resolve()
    repo = Path(__file__).resolve().parents[1]
    if path == repo or path.is_relative_to(repo):
        raise ValueError("Private voice data must be outside the repository")
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    if path.stat().st_mode & 0o077:
        raise ValueError("Private root must have mode 0700")
    for name in ("references", "profiles", "held-output", "backups"):
        directory = path / name
        if directory.is_symlink():
            raise ValueError("Private directories cannot be symlinks")
        directory.mkdir(mode=0o700, exist_ok=True)
        if directory.stat().st_mode & 0o077:
            raise ValueError("Private directories must have mode 0700")
    return path


def new_private_file(path, data):
    path = Path(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)


def secret_file(path, length):
    path = Path(path)
    if not path.exists() and not path.is_symlink():
        new_private_file(path, os.urandom(length))
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise ValueError("Secret must be a private regular file")
    data = path.read_bytes()
    if len(data) != length:
        raise ValueError("Invalid secret length")
    return data


def validate_member(name):
    p = PurePosixPath(name)
    if (len(p.parts) != 2 or p.parts[0] not in {"references", "profiles"}
            or p.parts[1] in {".", ".."} or str(p) != name or "\\" in name):
        raise ValueError("Backup member escapes private reference/profile directories")
    return p


def backup(root, output, key_file):
    from nacl.secret import SecretBox
    root = private_root(root)
    output, key_file = Path(output).resolve(), Path(key_file)
    if output == key_file.resolve() or key_file.resolve().is_relative_to(root / "references") or key_file.resolve().is_relative_to(root / "profiles"):
        raise ValueError("Keep the backup key outside archived directories")
    rows, size = [], 0
    for directory in (root / "references", root / "profiles"):
        for path in sorted(directory.iterdir()):
            if len(rows) >= 100:
                raise ValueError("Too many backup files")
            if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
                raise ValueError("Only private regular reference/profile files can be backed up")
            size += path.stat().st_size
            if size > MAX_BACKUP_BYTES:
                raise ValueError("Backup exceeds bounded reference/profile size")
            data = path.read_bytes()
            name = path.relative_to(root).as_posix()
            validate_member(name)
            rows.append({"name": name, "sha256": hashlib.sha256(data).hexdigest(),
                         "data": base64.b64encode(data).decode("ascii")})
    payload = json.dumps({"version": 1, "files": rows}).encode()
    encrypted = SecretBox(secret_file(key_file, SecretBox.KEY_SIZE)).encrypt(payload)
    new_private_file(output, encrypted)
    return {"files": len(rows), "source_bytes": size, "encrypted_bytes": len(encrypted)}


def restore(archive, key_file, destination):
    from nacl.secret import SecretBox
    archive, key_file = Path(archive), Path(key_file)
    if archive.stat().st_size > MAX_BACKUP_BYTES * 2:
        raise ValueError("Encrypted backup too large")
    if not key_file.is_file() or key_file.is_symlink():
        raise ValueError("Existing separate backup key required")
    payload = json.loads(SecretBox(secret_file(key_file, SecretBox.KEY_SIZE)).decrypt(archive.read_bytes()))
    if payload.get("version") != 1 or not isinstance(payload.get("files"), list) or len(payload["files"]) > 100:
        raise ValueError("Unsupported backup structure")
    checked, names, size = [], set(), 0
    for row in payload["files"]:
        member = validate_member(row["name"])
        if str(member) in names:
            raise ValueError("Duplicate backup member")
        names.add(str(member))
        data = base64.b64decode(row["data"], validate=True)
        size += len(data)
        if size > MAX_BACKUP_BYTES or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("Invalid backup contents")
        checked.append((member, data))
    destination = private_root(destination)
    if any((destination / name).exists() or (destination / name).is_symlink() for name, _ in checked):
        raise ValueError("Restore refuses to overwrite existing private files")
    for member, data in checked:
        new_private_file(destination / member, data)
    return {"restored_files": len(checked), "restored_bytes": size}
