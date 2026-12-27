"""WiiU Presence • local Discord bridge."""
import argparse
import errno
import os
import subprocess
import ipaddress
import json
import socket
import ssl
import sys
import unicodedata
from pathlib import Path
import time
from urllib.parse import quote
from urllib.request import urlopen

from pypresence import Presence
from pypresence.types import StatusDisplayType

DB = "https://raw.githubusercontent.com/flamingnineteen/richpresencewups-db/main"
APP = "1353248127469228074"  # Public RichPresenceWUPS application ID


def https(url, timeout):
    context = ssl.create_default_context()
    if sys.platform == "darwin" and Path("/etc/ssl/cert.pem").is_file():
        context.load_verify_locations(cafile="/etc/ssl/cert.pem")
    return urlopen(url, timeout=timeout, context=context)


def title_key(title):
    return "".join(c for c in unicodedata.normalize("NFD", title.casefold()) if c.isalnum())


def catalog():
    try:
        with https(DB + "/titles.json", timeout=5) as response:
            entries = json.load(response)
            images = {k.casefold(): v for k, v in entries.items() if isinstance(v, str)}
            print(f"Catalogue chargé • {len(images)} titres", flush=True)
            for title, filename in list(images.items()):
                images.setdefault(title_key(title), filename)
            return images
    except (OSError, ValueError, AttributeError) as error:
        print("Catalogue indisponible, image par défaut.", error)
        return {}


def activity(packet, images, now):
    try:
        version, seconds, title, game = packet.decode().split("\n")
        duration = int(seconds)
    except ValueError:
        return None
    if version != "WUP1" or not 0 <= duration <= 31536000:
        return None
    if not all(t.isprintable() and 2 <= len(t.strip()) <= 128 for t in (title, game)):
        return None
    icon = (images.get(title.casefold()) or images.get(title_key(title))
            or images.get(game.casefold()) or images.get(title_key(game)))
    return dict(name=game, details="Sur Wii U", state="Par Heivoli Network", start=int(now) - duration,
                status_display_type=StatusDisplayType.NAME,
                large_image=DB + "/icons/" + quote(icon, safe="") if icon else "preview",
                large_text=game)


def bind_relay(sock, port):
    try:
        sock.bind(("", port))
        return True
    except OSError as exc:
        if sys.platform == "darwin" and port == 5005 and exc.errno == errno.EADDRINUSE:
            try:
                label = f"gui/{os.getuid()}/dev.heivoli.WiiUPresence.Terminal"
                result = subprocess.run(["/bin/launchctl", "print", label],
                                        capture_output=True, text=True, timeout=3)
                for line in result.stdout.splitlines():
                    if line.strip().startswith("pid = "):
                        pid = line.split()[-1]
                        if pid.isdigit() and subprocess.run(
                            ["/usr/sbin/lsof", "-nP", "-a", "-p", pid, "-iUDP:5005"],
                            capture_output=True, timeout=3
                        ).returncode == 0:
                            print("WiiU Presence est déjà actif en arrière-plan. Tu peux fermer ce terminal.")
                            return False
            except (OSError, subprocess.TimeoutExpired):
                pass
        raise SystemExit(f"Port UDP {port} indisponible. {exc}") from exc


def serve(sock, console, images, app_id):
    client = last = None
    seen = retry = sent = 0
    try:
        while True:
            try:
                packet, addr = sock.recvfrom(2048)
            except socket.timeout:
                packet, addr = b"", ("", 0)
            now = time.monotonic()
            data = activity(packet, images, time.time()) if addr[0] == console else None
            if data:
                seen = now
            elif not last or now - seen < 18:
                continue
            if now < retry:
                continue
            if data and last and data["name"] == last["name"] and abs(
                    data["start"] - last["start"]) <= 2 and now - sent < 60:
                continue
            try:
                if client is None:
                    client = Presence(app_id)
                    client.connect()
                if data:
                    client.update(**data)
                    print(data["name"], "•", data["large_image"], flush=True)
                else:
                    client.clear()
                last, sent = data, now
            except Exception as error:
                print("Discord indisponible", type(error).__name__)
                client = last = None
                retry = now + 5
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("console", type=ipaddress.IPv4Address)
    parser.add_argument("--port", type=int, default=5005)
    parser.add_argument("--app-id", default=APP)
    args = parser.parse_args()
    import threading, updates
    threading.Thread(target=updates.background, daemon=True).start()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        if not bind_relay(sock, args.port):
            raise SystemExit(0)
        sock.settimeout(1)
        print("En attente de la Wii U", args.console)
        try:
            serve(sock, str(args.console), catalog(), args.app_id)
        except KeyboardInterrupt:
            pass
