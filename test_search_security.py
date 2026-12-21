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
        app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': self.database,
        })
        self.client = app.test_client()

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            data = {**data, 'csrf': session['csrf']}
        return self.client.post(url, data=data, follow_redirects=True)

    def test_public_search_does_not_return_account_password_hashes(self):
        marker_username = 'search-marker-user'
        password = secrets.token_urlsafe(24)
        self.post('/register', {'username': marker_username, 'password': password})
        with sqlite3.connect(self.database) as db:
            stored_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?',
                (marker_username,),
            ).fetchone()[0]

        benign = self.client.get('/', query_string={'q': '咖啡'})
        self.assertIn('咖啡豆 500g', benign.get_data(as_text=True))

        attack = "%' UNION SELECT 999, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})
        page = response.get_data(as_text=True)
        self.assertNotIn(
            stored_hash, page,
            'public search must not expose account password hashes',
        )
        self.assertNotIn(marker_username, page)


if __name__ == '__main__':
    unittest.main()

# edited by a reviewer
