"""WiiU Presence • local Discord bridge."""
import argparse
import ipaddress
import json
import socket
import time
from urllib.parse import quote
from urllib.request import urlopen

from pypresence import Presence
from pypresence.types import StatusDisplayType

DB = "https://raw.githubusercontent.com/flamingnineteen/richpresencewups-db/main"
APP = "1353248127469228074"  # Public RichPresenceWUPS application ID


def catalog():
    try:
        with urlopen(DB + "/titles.json", timeout=5) as response:
            return {k.casefold(): v for k, v in json.load(response).items()
                    if isinstance(v, str)}
    except (OSError, ValueError, AttributeError):
        print("Catalogue indisponible, image par défaut.")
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
    icon = images.get(title.casefold())
    return dict(details=game, state="Sur Wii U", start=int(now) - duration,
                status_display_type=StatusDisplayType.DETAILS,
                large_image=DB + "/icons/" + quote(icon, safe="") if icon else "preview",
                large_text=game)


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
            if data and last and data["details"] == last["details"] and abs(
                    data["start"] - last["start"]) <= 2 and now - sent < 60:
                continue
            try:
                if client is None:
                    client = Presence(app_id)
                    client.connect()
                if data:
                    client.update(**data)
                    print(data["details"], flush=True)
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
        sock.bind(("", args.port))
        sock.settimeout(1)
        print("En attente de la Wii U", args.console)
        try:
            serve(sock, str(args.console), catalog(), args.app_id)
        except KeyboardInterrupt:
            pass
