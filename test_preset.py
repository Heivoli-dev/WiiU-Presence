import unittest
from unittest.mock import patch
import preset


class Settings(unittest.TestCase):
    def test_validate(self):
        for ip, port, auto in [('8.8.8.8',5005,False), ('127.0.0.1',5005,False),
                               ('192.168.1.1',0,False), ('10.0.0.1',65536,False),
                               ('10.0.0.1',5005,'true'), ('10.0.0.1;exit',5005,True)]:
            with self.assertRaises(ValueError):
                preset.validate(dict(ip=ip,port=port,startup=auto))

    @patch('preset.bridge.serve')
    @patch('preset.bridge.catalog',return_value={})
    @patch('preset.threading.Thread.start')
    @patch('preset.socket.socket')
    @patch('preset.login')
    @patch('preset.Path.read_text',return_value='{"ip":"172.16.0.9","port":5089,"startup":true}')
    def test_launch(self, read, login, sock, start, catalog, serve):
        preset.main()
        login.assert_called_once_with(True)
        sock.return_value.__enter__.return_value.bind.assert_called_once_with(("",5089))
        self.assertEqual(serve.call_args.args[1], '172.16.0.9')
