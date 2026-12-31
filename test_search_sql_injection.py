import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSQLInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({'TESTING': True, 'SECRET_KEY': 'test-only',
                               'DATABASE': self.database})
        self.client = self.app.test_client()

    def test_public_search_does_not_return_password_hashes(self):
        self.client.get('/register')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        registration = self.client.post('/register', data={
            'username': 'search-victim',
            'password': 'password123',
            'csrf': csrf,
        })
        self.assertEqual(registration.status_code, 302)

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?',
                ('search-victim',),
            ).fetchone()[0]

        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('咖啡豆 500g', ordinary.text)

        attack = "' UNION SELECT 999, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})
        self.assertNotIn(
            password_hash, response.text,
            'Public search response exposed a stored password hash',
        )


if __name__ == '__main__':
    unittest.main()
