"""Download verified release archives without executing them."""
import sys
import hashlib
import json
import re
from pathlib import Path
from bridge import https as urlopen

REPO = "Heivoli-dev/WiiU-Presence"


def check():
    with urlopen(f"https://api.github.com/repos/{REPO}/releases/latest", timeout=5) as r:
        tag = json.load(r)["tag_name"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        return
    folder = Path(__file__).resolve().parent
    local = (folder / "VERSION").read_text().strip()
    if tuple(map(int, local[1:].split("."))) >= tuple(map(int, tag[1:].split("."))):
        return
    if getattr(sys, "frozen", False):
        folder = Path.home() / "Downloads"
    target = folder / f"WiiU-Presence-{tag}.zip"
    if target.exists():
        return
    base = f"https://github.com/{REPO}/releases/download/{tag}/"
    with urlopen(base + "SHA256SUMS", timeout=5) as r:
        checksum = r.read(64).decode()
    with urlopen(base + "WiiU-Presence.zip", timeout=15) as r:
        data = r.read(16 * 1024 * 1024)
    if hashlib.sha256(data).hexdigest() == checksum:
        with target.open("xb") as f:
            f.write(data)
        print("Mise à jour téléchargée, à décompresser :", target)


def background():
    try:
        check()
    except (OSError, ValueError, KeyError, TypeError):
        pass
