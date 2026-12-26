import unittest
from unittest.mock import Mock, patch
import socket
import bridge

GAME = b"WUP1\n90\nMARIO KART 8\nMario Kart 8"


class TestBridge(unittest.TestCase):
    def test_icon_timer(self):
        data = bridge.activity(GAME, {"mario kart 8": "kart.jpg"}, 1000)
        self.assertEqual(data["start"], 910)
        self.assertTrue(data["large_image"].endswith("/icons/kart.jpg"))
        self.assertEqual(data["name"], "Mario Kart 8")
        self.assertEqual(data["details"], "Sur Wii U")
        self.assertEqual(data["state"], "Par Heivoli Network")
        self.assertEqual(bridge.activity(GAME, {}, 1000)["large_image"], "preview")

    def test_logo_variants(self):
        images = {"mariokart8": "kart.jpg"}
        packet = "WUP1\n30\nMARIO KART™  8\nTitre local".encode()
        self.assertTrue(bridge.activity(packet, images, 100)["large_image"].endswith("/kart.jpg"))

    def test_invalid(self):
        for packet in [b"", b"\xff", GAME.replace(b"90", b"-1"), GAME + b"\nextra"]:
            self.assertIsNone(bridge.activity(packet, {}, 1000))

    @patch("bridge.Presence")
    def test_console_filter_change_and_timeout(self, rpc):
        sock = Mock()
        addr = ("192.168.1.2", 5005)
        sock.recvfrom.side_effect = [(GAME, ("other", 0)), (GAME, addr), (GAME, addr),
                                     (GAME.replace(b"Mario Kart 8", b"Zelda"), addr),
                                     socket.timeout(), KeyboardInterrupt()]
        with patch("bridge.time.monotonic", side_effect=[1, 2, 3, 4, 23]), self.assertRaises(KeyboardInterrupt):
            bridge.serve(sock, addr[0], {}, bridge.APP)
        self.assertEqual(rpc.return_value.update.call_count, 2)
        rpc.return_value.clear.assert_called_once()
