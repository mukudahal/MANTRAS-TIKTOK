"""Deterministic frame checkpointing for held Blender rendering."""
import hashlib
import json
from pathlib import Path
from PIL import Image


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def identity(blend, renderer, settings):
    return hashlib.sha256(json.dumps({"blend": digest(blend), "renderer": digest(renderer),
                                      "settings": settings}, sort_keys=True).encode()).hexdigest()


def frame_chunks(start, end, size):
    if any(type(v) is not int for v in (start,end,size)) or not 1 <= start <= end <= 5400 or not 1 <= size <= 120:
        raise ValueError("Invalid frame range or chunk size")
    return [list(range(i,min(i+size,end+1))) for i in range(start,end+1,size)]


def valid_frame(path, checksum, width=1080, height=1920):
    try:
        if not checksum or digest(path) != checksum:
            return False
        with Image.open(path) as im:
            if im.format != "PNG" or im.size != (width,height):
                return False
            im.load()
            return True
    except (OSError, ValueError, Image.DecompressionBombError):
        return False


def write_checkpoint(path, data):
    path = Path(path)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)


def resume(directory, key, frame_ids):
    directory = Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    path = directory/"checkpoint.json"
    try:
        data=json.loads(path.read_text())
        if data.get("identity") != key or not isinstance(data.get("frames"),dict):
            raise ValueError("Changed inputs")
    except (OSError,ValueError,AttributeError):
        data={"identity":key,"frames":{}}
    missing=[]
    for frame in frame_ids:
        filename=directory/f"frame-{frame:04d}.png"
        if not valid_frame(filename,data["frames"].get(str(frame))):
            data["frames"].pop(str(frame),None)
            filename.unlink(missing_ok=True)
            missing.append(frame)
    write_checkpoint(path,data)
    return data,missing
