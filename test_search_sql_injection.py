import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSqlInjectionTest(unittest.TestCase):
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

    def test_search_does_not_expose_user_password_hash(self):
        username = 'user-marker-' + secrets.token_hex(8)
        password = secrets.token_urlsafe(24)

        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        response = self.client.post(
            '/register',
            data={'username': username, 'password': password, 'csrf': csrf},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()[0]

        injection = "x%' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': injection})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            password_hash in response.get_data(as_text=True),
            'public search must not expose password hashes',
        )


if __name__ == '__main__':
    unittest.main()
