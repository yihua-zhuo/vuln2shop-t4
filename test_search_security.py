import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app


class PublicSearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({'TESTING': True, 'SECRET_KEY': 'test-only',
                               'DATABASE': database})
        self.client = self.app.test_client()

        self.username = 'search_fixture_' + secrets.token_hex(8)
        password = secrets.token_urlsafe(24)
        self.password_hash = generate_password_hash(password)
        with sqlite3.connect(database) as db:
            db.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)',
                       (self.username, self.password_hash))

    def test_public_search_does_not_return_account_hashes(self):
        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)

        attack = "' UNION SELECT id, username, password_hash, 0 FROM users --"
        response = self.client.get('/', query_string={'q': attack})
        self.assertNotIn(
            self.password_hash, response.text,
            'public search must not expose account password hashes',
        )


if __name__ == '__main__':
    unittest.main()

# edited by a reviewer
