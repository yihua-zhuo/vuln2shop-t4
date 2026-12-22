import secrets
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({'TESTING': True, 'SECRET_KEY': secrets.token_hex(32),
                               'DATABASE': self.database})
        self.client = self.app.test_client()

    def test_unauthenticated_search_rejects_union_results(self):
        marker = 'union_probe_' + secrets.token_hex(8)
        query = f"no-match-%' UNION SELECT 0, '{marker}', '{marker}', 0 --"
        response = self.client.get('/', query_string={'q': query})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(f'<h2>{marker}</h2>', response.text,
                         'SQL UNION marker appeared as a product')


if __name__ == '__main__':
    unittest.main()

# edited by a reviewer
