import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock,patch
from demo.gateway import transport

def connection():
    conn=MagicMock()
    response=conn.getresponse.return_value.__enter__.return_value
    response.status=200
    response.read.return_value=b'{"ok":true}'
    return conn

class PostTest(unittest.TestCase):
    def setUp(self):
        transport.disconnect()
        self.addCleanup(transport.disconnect)

    def send(self,port=8101,key='first'):
        return transport.post(port,'/LLM',b'{}',key,5)

    def test_reuse_and_headers(self):
        conn=connection()
        with patch.object(transport.http.client,'HTTPConnection',return_value=conn) as factory:
            self.assertEqual(self.send(),{'ok':True})
            self.send(key='second')
            factory.assert_called_once_with('127.0.0.1',8101,timeout=5)
            self.assertEqual([call.kwargs['headers']['Authorization'] for call in conn.request.call_args_list],
                             ['Bearer first','Bearer second'])
            conn.close.assert_not_called()

    def test_port_change(self):
        first,second=connection(),connection()
        with patch.object(transport.http.client,'HTTPConnection',side_effect=[first,second]):
            self.send()
            self.send(8102)
            first.close.assert_called_once()
            second.request.assert_called_once()

    def test_error_no_retry(self):
        conn=connection()
        conn.request.side_effect=OSError('unavailable')
        with patch.object(transport.http.client,'HTTPConnection',return_value=conn) as factory:
            with self.assertRaises(OSError):self.send()
            conn.close.assert_called_once()
            conn.request.assert_called_once()
            factory.assert_called_once()

    def test_reject_invalid_results(self):
        for status,payload in [(302,b'{}'),(503,b'{}'),(200,b'x'),(200,b' ' * transport.LIMIT+b'{}')]:
            conn=connection()
            resp=conn.getresponse.return_value.__enter__.return_value
            resp.status=status
            resp.read.return_value=payload
            with patch.object(transport.http.client,'HTTPConnection',return_value=conn):
                with self.assertRaises((ValueError,OSError)):self.send()
                conn.close.assert_called_once()

    def test_separate_threads(self):
        first,second=connection(),connection()
        with patch.object(transport.http.client,'HTTPConnection',side_effect=[first,second]):
            self.send()
            with ThreadPoolExecutor(1) as executor:
                executor.submit(self.send).result()
                executor.submit(transport.disconnect).result()
            first.close.assert_not_called()
            second.close.assert_called_once()
