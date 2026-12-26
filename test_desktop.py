import os
import unittest
from unittest.mock import patch, Mock
import socket
import desktop
from test_bridge import GAME


class DesktopTests(unittest.TestCase):
    def test_controls(self):
        data = desktop.bridge.activity(GAME, {}, 100)
        opts = dict(desktop.DEFAULTS, logo=False, timer=False)
        public = desktop.visible(data, "Mario", opts)
        self.assertNotIn("start", public)
        self.assertNotIn("large_image", public)
        self.assertIsNone(desktop.visible(data, "Wii U Menu", opts))
        self.assertIsNone(desktop.visible(data, "Mario", dict(opts, hidden=["Mario"])))
        self.assertIsNone(desktop.visible(data, "Mario", dict(opts, share=False)))

    @patch("desktop.bridge.Presence")
    def test_pair_pause(self, rpc):
        ip = "192.168.1.10"
        sock = Mock()
        def receive(_):
            self.assertFalse(rpc.called)
            yield GAME, (ip, 5005)
            self.assertEqual(desktop.candidate, ip)
            self.assertFalse(rpc.called)
            desktop.prefs["console"] = ip
            yield GAME, (ip, 5005)
            rpc.return_value.update.assert_called_once()
            desktop.prefs["share"] = False
            yield GAME, (ip, 5005)
            rpc.return_value.clear.assert_called_once()
            desktop.stop.set()
            raise socket.timeout
        packets = receive(None)
        sock.recvfrom.side_effect = lambda _: next(packets)
        with patch.dict(desktop.prefs, desktop.DEFAULTS), patch("desktop.stop", desktop.threading.Event()):
            desktop.listen(sock, {})

    def test_icon(self):
        import subprocess
        import sys
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
        subprocess.run([sys.executable, "-c",
                        "import desktop as d; app=d.QApplication([]); "
                        "assert not d.icon(True).isNull() and not d.icon(False).isNull()"],
                       env=env, check=True)
