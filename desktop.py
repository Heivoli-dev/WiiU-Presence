"""WiiU Presence menu bar application."""
import ipaddress
import json
import os
import plistlib
import socket
import sys
import threading
import time
import webbrowser
from contextlib import suppress
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QIcon, QPainter, QPixmap, QColor
from PySide6.QtNetwork import QNetworkInterface
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu

import bridge
import updates

HOME = Path.home() / ".wiiu-presence"
SETTINGS = HOME / "settings.json"
LABEL = "dev.heivoli.WiiUPresence"
LOGIN = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
DEFAULTS = dict(share=True, logo=True, timer=True, menu=False, hidden=[], console="")
prefs = DEFAULTS.copy()
status = "En attente de la Wii U"
candidate = ""
current = None
stop = threading.Event()


def save(**changes):
    prefs.update(changes)
    tmp = SETTINGS.with_suffix(".tmp")
    tmp.write_text(json.dumps(prefs))
    tmp.replace(SETTINGS)


def login(enable=None):
    cmd = [sys.executable]
    if not getattr(sys, "frozen", False):
        cmd.append(str(Path(__file__).resolve()))
    if sys.platform == "darwin":
        if enable:
            LOGIN.parent.mkdir(parents=True, exist_ok=True)
            LOGIN.write_bytes(plistlib.dumps(dict(Label=LABEL, ProgramArguments=cmd, RunAtLoad=True)))
        elif enable is False:
            LOGIN.unlink(missing_ok=True)
        return LOGIN.exists()
    if sys.platform == "win32":
        import winreg
        import subprocess
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            if enable:
                winreg.SetValueEx(key, LABEL, 0, winreg.REG_SZ, subprocess.list2cmdline(cmd))
            elif enable is False:
                with suppress(FileNotFoundError):
                    winreg.DeleteValue(key, LABEL)
            with suppress(FileNotFoundError):
                return bool(winreg.QueryValueEx(key, LABEL)[0])
    return False


def visible(data, title, options):
    if not data or not options["share"] or title in options["hidden"]:
        return None
    if not options["menu"] and title.casefold().strip() in ("wii u menu", "wii u™ menu"):
        return None
    result = data.copy()
    if not options["timer"]:
        result.pop("start")
    if not options["logo"]:
        result.pop("large_image")
        result.pop("large_text")
    return result


def listen(sock, images):
    global status, candidate, current
    client = last = None
    seen = retry = sent = 0
    source = title = ""
    try:
        while not stop.is_set():
            try:
                packet, (ip, _) = sock.recvfrom(2048)
                addr = ipaddress.ip_address(ip)
                if addr.is_private and not addr.is_unspecified and ip == (prefs["console"] or candidate or ip):
                    data = bridge.activity(packet, images, time.time())
                    if data:
                        source = candidate = ip
                        title = packet.decode().split("\n")[2]
                        current = (title, data)
                        seen = time.monotonic()
            except socket.timeout:
                pass
            now = time.monotonic()
            if now - seen >= 18 or (source and source != prefs["console"] and prefs["console"]):
                current = None
                candidate = ""
            data = visible(current[1], title, prefs) if current and source == prefs["console"] else None
            if data is None:
                status = ("En attente de la Wii U" if not current else
                          "Confirme ta Wii U" if not prefs["console"] else "Activité masquée")
                if last:
                    try:
                        client.clear()
                    except Exception:
                        with suppress(Exception):
                            client.close()
                        client = None
                    last = None
                continue
            if now < retry:
                status = "En attente de Discord"
                continue
            if last and abs(data.get("start", 0) - last.get("start", 0)) <= 2 and "start" in last and "start" in data:
                data["start"] = last["start"]
            if last == data and now - sent < 60:
                continue
            try:
                if client is None:
                    client = bridge.Presence(bridge.APP)
                    client.connect()
                client.update(**data)
                last, sent = data, now
                status = "Partagé sur Discord"
            except Exception:
                with suppress(Exception):
                    client.close()
                client = last = None
                retry = now + 5
                status = "En attente de Discord"
    finally:
        if client:
            with suppress(Exception):
                client.clear()
            with suppress(Exception):
                client.close()


def run():
    global status
    images = {}
    threading.Thread(target=lambda: images.update(bridge.catalog()), daemon=True).start()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.bind(("", 5005))
        except OSError:
            status = "Port 5005 indisponible • ferme l’autre relais"
            return
        sock.settimeout(.4)
        listen(sock, images)


def icon(active):
    pix = QPixmap(96, 96)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#00acc9" if active else "#547389"))
    p.drawRoundedRect(QRectF(1, 13, 94, 70), 22, 22)
    p.setBrush(Qt.white)
    p.drawRoundedRect(QRectF(25, 26, 46, 44), 7, 7)
    p.drawRect(7, 44, 14, 5)
    p.drawRect(12, 39, 5, 15)
    for x, y in [(76, 48), (83, 39)]:
        p.drawEllipse(x, y, 8, 8)
    p.end()
    return QIcon(pix)


def main():
    HOME.mkdir(exist_ok=True)
    if SETTINGS.exists():
        with suppress(ValueError, OSError):
            prefs.update(json.loads(SETTINGS.read_text()))
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("WiiU Presence")
    icons = [icon(False), icon(True)]
    tray = QSystemTrayIcon(icons[0])
    menu = QMenu()
    tray.setContextMenu(menu)
    menu.addAction("WiiU Presence  ·  0.2.0").setEnabled(False)
    state = menu.addAction(status)
    state.setEnabled(False)
    game = menu.addAction("")
    game.setEnabled(False)
    pair = menu.addAction("")
    pair.triggered.connect(lambda: save(console="" if prefs["console"] else candidate))
    menu.addSeparator()
    for key, label in [("share", "Partager mon activité"), ("logo", "Afficher le logo"),
                       ("timer", "Afficher le chrono"), ("menu", "Partager le menu Wii U")]:
        action = menu.addAction(label)
        action.setCheckable(True)
        action.setChecked(prefs[key])
        action.triggered.connect(lambda checked, k=key: save(**{k: checked}))
    hide = menu.addAction("Masquer ce jeu")
    hide.setCheckable(True)

    def toggle(checked):
        if current:
            title = current[0]
            hidden = set(prefs["hidden"])
            (hidden.add if checked else hidden.discard)(title)
            save(hidden=sorted(hidden))
    hide.triggered.connect(toggle)
    startup = menu.addAction("Lancer à l’ouverture de session")
    startup.setCheckable(True)
    startup.setChecked(login())
    startup.triggered.connect(login)
    menu.addSeparator()
    addresses = menu.addMenu("Adresse à saisir dans Aroma")
    def refresh_ips():
        addresses.clear()
        for addr in QNetworkInterface.allAddresses():
            if addr.toIPv4Address() and not addr.isLoopback() and ipaddress.ip_address(addr.toString()).version == 4:
                addresses.addAction(addr.toString()).setEnabled(False)
        if addresses.isEmpty():
            addresses.addAction("Vérifie le Wi-Fi").setEnabled(False)
    addresses.aboutToShow.connect(refresh_ips)
    menu.addAction("Guide et mises à jour", lambda: webbrowser.open("https://github.com/" + updates.REPO))
    menu.addAction("Quitter", app.quit)

    def refresh():
        entry = current
        state.setText(status)
        game.setVisible(bool(entry))
        hide.setVisible(bool(entry))
        if entry:
            title, data = entry
            minutes, seconds = divmod(max(0, int(time.time()) - data["start"]), 60)
            game.setText(data["details"].replace("&", "&&") + f"  ·  {minutes}:{seconds:02}")
            hide.setChecked(title in prefs["hidden"])
        pair.setVisible(bool(prefs["console"] or candidate))
        pair.setText("Oublier la Wii U  ·  " + prefs["console"] if prefs["console"] else "Associer la Wii U  ·  " + candidate)
        tray.setIcon(icons[bool(entry)])
        tray.setToolTip("WiiU Presence — " + status)
    timer = QTimer()
    timer.timeout.connect(refresh)
    timer.start(1000)
    menu.aboutToShow.connect(refresh)
    refresh()
    tray.show()
    if sys.platform == "win32":
        tray.activated.connect(lambda reason: menu.popup(tray.geometry().center()) if reason == QSystemTrayIcon.Trigger else None)
    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    threading.Thread(target=updates.background, daemon=True).start()
    app.exec()
    stop.set()
    worker.join(2)
    tray.hide()


if __name__ == "__main__":
    main()
