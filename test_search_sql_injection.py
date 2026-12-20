import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': self.database,
        })
        self.client = self.app.test_client()

    def test_public_search_does_not_return_user_records(self):
        username_marker = f'search-fixture-{secrets.token_hex(12)}'
        hash_marker = secrets.token_hex(32)
        with sqlite3.connect(self.database) as db:
            db.execute(
                'INSERT INTO users (username, password_hash) VALUES (?, ?)',
                (username_marker, hash_marker),
            )

        query = "' UNION SELECT 0, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': query})

        self.assertNotIn(username_marker, response.get_data(as_text=True))
        self.assertNotIn(hash_marker, response.get_data(as_text=True))


if __name__ == '__main__':
    unittest.main()
