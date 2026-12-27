"""Interactive launcher for the original lightweight relay."""
import argparse
import ipaddress
import socket
import threading
import time
from pathlib import Path

import bridge
import updates

PAIR = Path.home() / ".wiiu-presence" / "terminal-ip"


def discover(sock, path):
    print("En attente de la Wii U sur le port 5005…")
    ignored = set()
    while True:
        packet, (ip, _) = sock.recvfrom(2048)
        if ip in ignored or not ipaddress.IPv4Address(ip).is_private:
            continue
        data = bridge.activity(packet, {}, time.time())
        if not data:
            continue
        print(f"Wii U détectée • {ip} • {data['name']}")
        if input("Associer et partager sur Discord ? [o/N] ").strip().lower() in ("o", "oui"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(ip)
            return ip
        ignored.add(ip)
        print("Adresse ignorée jusqu’au prochain lancement.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Associer une autre console")
    args = parser.parse_args()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        if not bridge.bind_relay(sock, 5005):
            if args.reset:
                print("Association conservée. Arrête le relais automatique avant de la réinitialiser.")
            return
        if args.reset:
            PAIR.unlink(missing_ok=True)
        print("Ouvre Discord sur ce Mac. Ctrl+C pour arrêter.")
        threading.Thread(target=updates.background, daemon=True).start()
        ip = str(ipaddress.IPv4Address(PAIR.read_text().strip())) if PAIR.exists() else discover(sock, PAIR)
        print(f"Console associée • {ip} • En attente du prochain signal…")
        print("Si son IP a changé, relance avec l’option --reset.")
        sock.settimeout(1)
        bridge.serve(sock, ip, bridge.catalog(), bridge.APP)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPartage arrêté.")
