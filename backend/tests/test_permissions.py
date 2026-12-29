import os
import unittest

os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['SECRET_KEY'] = 'test-secret-key-32-bytes-minimum-0000'
os.environ['JWT_SECRET_KEY'] = 'test-jwt-secret-key-32-bytes-minimum'

from flask_jwt_extended import create_access_token
from app import app, db
from app.models import RecognitionRecord, User


class PermissionTestCase(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.context = app.app_context()
        self.context.push()
        db.create_all()

        self.admin = User(username='admin', password='not-used', role='admin')
        self.owner = User(username='owner', password='not-used', role='user')
        self.other = User(username='other', password='not-used', role='user')
        db.session.add_all([self.admin, self.owner, self.other])
        db.session.flush()

        self.record = RecognitionRecord(
            user_id=self.owner.id,
            image_path='uploads/test.jpg',
            plate_number='浙A12345',
            confidence=0.9
        )
        db.session.add(self.record)
        db.session.commit()

        self.client = app.test_client()
        self.admin_headers = self.auth_headers(self.admin)
        self.owner_headers = self.auth_headers(self.owner)
        self.other_headers = self.auth_headers(self.other)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    @staticmethod
    def auth_headers(user):
        token = create_access_token(identity=str(user.id))
        return {'Authorization': f'Bearer {token}'}

    def test_admin_routes_require_authentication(self):
        self.assertEqual(self.client.get('/api/admin/users').status_code, 401)
        self.assertEqual(self.client.get('/api/admin/config').status_code, 401)

    def test_admin_routes_reject_non_admin_users(self):
        response = self.client.get('/api/admin/users', headers=self.owner_headers)
        self.assertEqual(response.status_code, 403)

        response = self.client.delete(
            f'/api/admin/users/{self.other.id}',
            headers=self.owner_headers
        )
        self.assertEqual(response.status_code, 403)
        self.assertIsNotNone(db.session.get(User, self.other.id))

    def test_admin_can_access_admin_routes(self):
        response = self.client.get('/api/admin/users', headers=self.admin_headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()), 3)

    def test_user_cannot_verify_another_users_record(self):
        response = self.client.put(
            f'/api/recognition/records/{self.record.id}/verify',
            headers=self.other_headers,
            json={'plate_number': '浙A88888'}
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(self.record.is_verified)

    def test_owner_can_verify_own_record(self):
        response = self.client.put(
            f'/api/recognition/records/{self.record.id}/verify',
            headers=self.owner_headers,
            json={'plate_number': '浙A88888'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.record.is_verified)
        self.assertEqual(self.record.verified_plate_number, '浙A88888')

    def test_admin_can_verify_any_record(self):
        response = self.client.put(
            f'/api/recognition/records/{self.record.id}/verify',
            headers=self.admin_headers,
            json={'plate_number': '浙A66666'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.record.verified_plate_number, '浙A66666')


if __name__ == '__main__':
    unittest.main()
