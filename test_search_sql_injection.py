import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app
from werkzeug.security import generate_password_hash


class PublicSearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({'TESTING': True, 'DATABASE': database})
        self.client = self.app.test_client()

        marker = secrets.token_hex(16)
        self.username_marker = 'private_user_' + marker
        self.password_hash_marker = generate_password_hash(secrets.token_hex(32))
        with sqlite3.connect(database) as db:
            db.execute(
                'INSERT INTO users (username, password_hash) VALUES (?, ?)',
                (self.username_marker, self.password_hash_marker),
            )

    def test_public_search_does_not_expose_user_records(self):
        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('咖啡豆 500g', ordinary.text)

        attack = "%' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            self.password_hash_marker in response.text,
            'injected search exposed a stored password hash',
        )
        self.assertNotIn(self.username_marker, response.text)


if __name__ == '__main__':
    unittest.main()
