import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSQLInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = Path(self.tmp.name) / 'shop.db'
        self.app = create_app({
            'TESTING': True,
            'DATABASE': str(self.database),
        })
        self.client = self.app.test_client()

    def register(self, username, password):
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        return self.client.post('/register', data={
            'username': username,
            'password': password,
            'csrf': csrf,
        })

    def test_public_search_does_not_return_user_password_hashes(self):
        username = 'search-visible-user'
        password = secrets.token_urlsafe(24)
        self.assertEqual(self.register(username, password).status_code, 302)

        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('咖啡豆 500g', ordinary.get_data(as_text=True))

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()[0]

        attack = "' UNION SELECT 1, username, password_hash, 0 FROM users /*"
        response = self.client.get('/', query_string={'q': attack})
        self.assertFalse(
            password_hash in response.get_data(as_text=True),
            'public search exposed a user password hash',
        )


if __name__ == '__main__':
    unittest.main()
