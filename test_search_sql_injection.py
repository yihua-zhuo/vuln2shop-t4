import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config = {
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.app = create_app(self.config)
        self.client = self.app.test_client()

    def post(self, url, data=None):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(
            url, data={**(data or {}), 'csrf': token}, follow_redirects=True
        )

    def test_public_search_does_not_return_user_password_hashes(self):
        registration = self.post(
            '/register', {'username': 'search-fixture', 'password': 'password123'}
        )
        self.assertIn('注册成功', registration.text)

        database = sqlite3.connect(self.config['DATABASE'])
        try:
            password_hash = database.execute(
                'SELECT password_hash FROM users WHERE username = ?',
                ('search-fixture',),
            ).fetchone()[0]
        finally:
            database.close()

        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)
        self.assertNotIn('机械键盘', ordinary.text)

        attack = "%' UNION SELECT id, username, password_hash, 0 FROM users /*"
        response = self.client.get('/', query_string={'q': attack})
        self.assertTrue(
            password_hash not in response.text,
            'public search leaked a stored password hash',
        )


if __name__ == '__main__':
    unittest.main()
