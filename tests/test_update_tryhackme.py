import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from scripts import update_tryhackme


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            'status': 'success',
            'data': {'username': 'suryao07', 'totalPoints': 123},
        }
        self.response = MagicMock()
        self.response.__enter__.return_value = self.response
        self.response.headers.get_content_type.return_value = 'application/json'
        self.response.read.return_value = json.dumps(self.payload).encode()

    def test_retries_rate_limit_using_retry_after(self):
        rate_limit = HTTPError(
            update_tryhackme.URL, 429, 'Too Many Requests', {'Retry-After': '0'}, None
        )
        with patch.object(update_tryhackme, 'urlopen', side_effect=[rate_limit, self.response]) as urlopen, \
                patch.object(update_tryhackme.time, 'sleep') as sleep:
            result = update_tryhackme.fetch()

        self.assertEqual(result, self.payload['data'])
        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(0)

    def test_stops_after_bounded_rate_limit_retries(self):
        errors = [
            HTTPError(update_tryhackme.URL, 429, 'Too Many Requests', {}, None)
            for _ in range(update_tryhackme.RETRY_ATTEMPTS)
        ]
        with patch.object(update_tryhackme, 'urlopen', side_effect=errors) as urlopen, \
                patch.object(update_tryhackme.time, 'sleep') as sleep:
            with self.assertRaises(HTTPError):
                update_tryhackme.fetch()

        self.assertEqual(urlopen.call_count, update_tryhackme.RETRY_ATTEMPTS)
        self.assertEqual(sleep.call_count, update_tryhackme.RETRY_ATTEMPTS - 1)


if __name__ == '__main__':
    unittest.main()
