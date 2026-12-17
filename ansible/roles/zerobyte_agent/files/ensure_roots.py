"""Add missing trusted roots without changing an enrolled agent's identity."""
import json
import os
import stat
import sys
import tempfile
import unicodedata
import uuid
from pathlib import Path


def ensure_roots(config_path, requested):
    config_path = Path(config_path)
    metadata = config_path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != 0 or stat.S_IMODE(metadata.st_mode) != 0o600:
        raise ValueError("Agent configuration must be a root-owned regular file with mode 0600")
    original = config_path.read_bytes()
    config = json.loads(original)
    roots = config["roots"]
    if not isinstance(roots, list) or not config.get("token") or not config.get("controllerUrl"):
        raise ValueError("Invalid enrolled agent configuration")
    paths = {Path(root["path"]).expanduser().resolve() for root in roots}
    labels = {root["label"].casefold() for root in roots}
    changed = False
    for raw in requested:
        path = Path(raw)
        if not path.is_absolute():
            raise ValueError("Trusted root must be absolute")
        path = path.resolve(strict=True)
        if not path.is_dir() or path == Path("/"):
            raise ValueError("Trusted root must be a directory other than /")
        if path in paths:
            continue
        base = "".join(c for c in path.name if unicodedata.category(c) not in ("Cc", "Cf")).strip()[:80] or "Root folder"
        label = base
        suffix = 2
        while label.casefold() in labels:
            label = f"{base} ({suffix})"
            suffix += 1
        roots.append({"id": str(uuid.uuid4()), "label": label, "path": str(path), "allowBackup": True})
        paths.add(path)
        labels.add(label.casefold())
        changed = True
    if not changed:
        return False
    if len(roots) > 100:
        raise ValueError("Zerobyte supports at most 100 trusted roots")
    fd, staged = tempfile.mkstemp(prefix=".agent-roots-", dir=config_path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            os.fchmod(handle.fileno(), 0o600)
            json.dump(config, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        if config_path.read_bytes() != original:
            raise ValueError("Agent configuration changed concurrently; retry later")
        os.replace(staged, config_path)
    finally:
        if os.path.exists(staged):
            os.unlink(staged)
    return True


if __name__ == "__main__":
    try:
        print("changed" if ensure_roots(sys.argv[1], json.loads(sys.argv[2])) else "unchanged")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Cannot reconcile agent roots: {type(exc).__name__}", file=sys.stderr)
        sys.exit(1)
