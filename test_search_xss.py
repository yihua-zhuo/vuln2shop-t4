import secrets
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchEscapingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.app = create_app(config)
        self.client = self.app.test_client()

    def test_search_term_is_rendered_as_text(self):
        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('咖啡豆', ordinary.text)

        response = self.client.get('/', query_string={'q': '<em>marker</em>'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('搜索关键词：&lt;em&gt;marker&lt;/em&gt;', response.text)


if __name__ == '__main__':
    unittest.main()
