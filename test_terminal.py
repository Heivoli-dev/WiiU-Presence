import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import terminal


class TerminalTests(unittest.TestCase):
    @patch("builtins.input", side_effect=["n", "oui"])
    def test_pair(self, answer):
        sock = Mock()
        game = b"WUP1\n30\nMARIO KART 8\nMario Kart 8"
        sock.recvfrom.side_effect = [(b"?", ("192.168.1.1", 1)),
                                     (game, ("192.168.1.2", 1)),
                                     (game, ("192.168.1.2", 1)),
                                     (game, ("192.168.1.3", 1))]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "terminal-ip"
            self.assertEqual(terminal.discover(sock, path), "192.168.1.3")
            self.assertEqual(path.read_text(), "192.168.1.3")
            self.assertEqual(answer.call_count, 2)

    @patch("terminal.bridge.serve")
    @patch("terminal.bridge.catalog", return_value={})
    @patch("terminal.socket.socket")
    @patch("terminal.threading.Thread.start")
    @patch("sys.argv", ["terminal.py"])
    def test_reconnect(self, start, sock, catalog, serve):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "terminal-ip"
            path.write_text("192.168.1.4")
            with patch.object(terminal, "PAIR", path):
                terminal.main()
            self.assertEqual(serve.call_args.args[1], "192.168.1.4")
