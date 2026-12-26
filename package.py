"""Build the native tray executable for this platform."""
import sys
import plistlib
from pathlib import Path
from PyInstaller.__main__ import run

args = ["--noconfirm", "--windowed", "--name", "WiiU Presence", "--add-data", "VERSION:."]
if sys.platform == "win32":
    args += ["--onefile"]
run(args + ["desktop.py"])
if sys.platform == "darwin":
    import subprocess
    bundle = Path("dist/WiiU Presence.app")
    info = bundle / "Contents/Info.plist"
    props = plistlib.loads(info.read_bytes())
    props.update(LSUIElement=True, CFBundleIdentifier="dev.heivoli.WiiUPresence",
                 CFBundleShortVersionString=Path("VERSION").read_text().strip()[1:],
                 NSLocalNetworkUsageDescription="Recevoir l’activité de ta Wii U sur le réseau local.")
    info.write_bytes(plistlib.dumps(props))
    subprocess.run(["xattr", "-cr", str(bundle)], check=True)
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(bundle)], check=True)
