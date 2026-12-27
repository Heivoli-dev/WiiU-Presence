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

    @patch("sys.platform", "darwin")
    @patch("terminal.bridge.subprocess.run")
    def test_running_agent_and_port_conflict(self, run):
        import errno
        sock = Mock()
        sock.bind.side_effect = OSError(errno.EADDRINUSE, "Address already in use")
        agent = Mock(stdout="\tpid = 123\n")
        run.side_effect = [agent, Mock(returncode=0), agent, Mock(returncode=1)]
        self.assertFalse(terminal.bridge.bind_relay(sock, 5005))
        with self.assertRaises(SystemExit):
            terminal.bridge.bind_relay(sock, 5005)
        with self.assertRaises(SystemExit):
            terminal.bridge.bind_relay(sock, 5006)

    @patch("sys.argv", ["terminal.py", "--reset"])
    @patch("terminal.bridge.bind_relay", return_value=False)
    def test_busy_reset_keeps_pairing(self, bind):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "terminal-ip"
            path.write_text("192.168.1.4")
            with patch.object(terminal, "PAIR", path):
                terminal.main()
            self.assertEqual(path.read_text(), "192.168.1.4")
