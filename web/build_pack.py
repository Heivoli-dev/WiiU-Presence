"""Build the static configurator assets from a release ZIP and npm fflate."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import shutil
import sys

web = Path(__file__).resolve().parent
release, assets, fflate = map(Path, sys.argv[1:])
for name in ("preset.css", "preset.js"):
    shutil.copyfile(web / name, assets / name)
shutil.copyfile(fflate / "umd/index.js", assets / "fflate.js")
shutil.copyfile(fflate / "LICENSE", assets / "fflate-license.txt")
with ZipFile(release) as src, ZipFile(assets / "presence-base.zip", "w", ZIP_DEFLATED) as out:
    for name in src.namelist():
        if name.endswith("/") or name in ("preset.py", "connexion.json"):
            continue
        data = src.read(name)
        if name.endswith((".command", ".bat")):
            data = data.replace(b"terminal.py", b"preset.py")
            out.writestr(name.replace("WiiU Presence", "Desactiver demarrage"), data.replace(b"preset.py", b"preset.py --disable"))
        if name == "README.md":
            data = ("# Pack personnalisé\n\nLance WiiU Presence.command (Mac) ou WiiU Presence.bat (Windows) avec Python 3.13 installé. L’IP de la console est déjà configurée. Dans Aroma, saisis l’IP du PC et le port affichés au lancement. Ignore les instructions d’association du pack standard ci-dessous. Pour arrêter le lancement automatique, exécute « Desactiver demarrage ».\n\n".encode() + data)
        out.writestr(name, data)
    out.write(web.parent / "preset.py", "preset.py")
