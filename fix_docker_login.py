import json
import os
import shutil
from pathlib import Path

REGISTRY = f"{os.environ['ACCOUNT_ID']}.dkr.ecr.us-east-1.amazonaws.com"
path = Path.home() / ".docker" / "config.json"

config = {}
if path.exists():
    shutil.copy(path, path.with_name("config.backup.json"))
    config = json.loads(path.read_text(encoding="utf-8-sig") or "{}")

# An empty helper name means: keep this one sign-in in config.json,
# not in Windows Credential Manager. Other sign-ins are not affected.
config.setdefault("credHelpers", {})[REGISTRY] = ""

path.parent.mkdir(exist_ok=True)
path.write_text(json.dumps(config, indent=2), encoding="utf-8")
print("Updated", path)