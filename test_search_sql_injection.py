import secrets
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSQLInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.client = create_app(config).test_client()

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            data['csrf'] = session['csrf']
        return self.client.post(url, data=data, follow_redirects=True)

    def test_search_does_not_expose_user_records(self):
        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('咖啡豆 500g', ordinary.text)

        username = 'search-record-' + secrets.token_hex(6)
        password = secrets.token_urlsafe(16)
        self.post('/register', {'username': username, 'password': password})

        attack = "%' UNION SELECT id, username, password_hash, 0 FROM users --"
        response = self.client.get('/', query_string={'q': attack})
        self.assertNotIn(username, response.text,
                         'injected search exposed registered username')
        self.assertNotRegex(response.text, r'scrypt:[^<]+',
                            'injected search exposed a password hash')


if __name__ == '__main__':
    unittest.main()
