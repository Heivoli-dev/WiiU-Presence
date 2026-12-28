"""Run a browser-generated preset. Never interpret settings as commands."""
import ipaddress
import json
import plistlib
import shutil
import socket
import subprocess
import sys
import threading
from pathlib import Path

import bridge
import updates

ROOT = Path(__file__).resolve().parent
LABEL = "dev.heivoli.WiiUPresence.Terminal"


def validate(data):
    ip, port, auto = data["ip"], data["port"], data["startup"]
    if (type(ip) is not str or not any(ipaddress.IPv4Address(ip) in ipaddress.ip_network(net)
            for net in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12"))
            or type(port) is not int or not 1024 <= port <= 65535 or type(auto) is not bool):
        raise ValueError("Adresse privée, port ou option de démarrage invalide.")
    return ip, port, auto


def login(enable):
    if sys.platform == "darwin":
        plist = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
        if not enable:
            plist.unlink(missing_ok=True)
            return
        import pypresence
        dest = Path.home() / "Library/Application Support/Heivoli/WiiU-Presence"
        dest.mkdir(parents=True, exist_ok=True)
        if dest != ROOT:
            for name in ("preset.py", "connexion.json", "bridge.py", "updates.py", "VERSION"):
                shutil.copy2(ROOT / name, dest / name)
            shutil.copytree(Path(pypresence.__file__).parent, dest / "pypresence", dirs_exist_ok=True)
        plist.parent.mkdir(parents=True, exist_ok=True)
        args = [str(Path(sys.executable).resolve()), "-B", "-s", str(dest / "preset.py"), "--background"]
        tmp = plist.with_suffix(".tmp")
        tmp.write_bytes(plistlib.dumps(dict(Label=LABEL, ProgramArguments=args, RunAtLoad=True,
            WorkingDirectory=str(dest), StandardErrorPath=str(dest / "error.log"))))
        tmp.replace(plist)
    elif sys.platform == "win32":
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
            if enable:
                cmd = subprocess.list2cmdline([str(Path(sys.executable).with_name("pythonw.exe")),
                                              str(ROOT / "preset.py"), "--background"])
                winreg.SetValueEx(key, LABEL, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, LABEL)
                except FileNotFoundError:
                    pass
    else:
        raise SystemExit("Démarrage automatique disponible sur Mac et Windows.")


def main():
    if "--disable" in sys.argv:
        login(False)
        path = ROOT / "connexion.json"
        data = json.loads(path.read_text())
        data["startup"] = False
        path.write_text(json.dumps(data, indent=2))
        print("Démarrage automatique désactivé pour la prochaine session.")
        return
    ip, port, auto = validate(json.loads((ROOT / "connexion.json").read_text()))
    if auto and "--background" not in sys.argv:
        login(True)
        print("Démarrage automatique configuré dès la prochaine ouverture de session.")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        if not bridge.bind_relay(sock, port):
            print("Si les réglages ont changé, rouvre ta session pour les appliquer.")
            return
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
            try:
                route.connect((ip, port))
                print("Dans Aroma → Advanced, saisis", route.getsockname()[0], "et le port", port)
            except OSError:
                print("Vérifie ta connexion au réseau local.")
        print("Console", ip, "• Ouvre Discord et garde ce terminal ouvert.")
        threading.Thread(target=updates.background, daemon=True).start()
        sock.settimeout(1)
        bridge.serve(sock, ip, bridge.catalog(), bridge.APP)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Partage arrêté.")
