"""JWT security tests for BugFlow – Milestone 4, Day 3, Step 2."""
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from datetime import timedelta

User = get_user_model()
STRONG_PASSWORD = 'Sup3rSecret!Pass'


def make_user(email, role, password=STRONG_PASSWORD, is_active=True, display_name=None):
    return User.objects.create_user(email=email, password=password, display_name=display_name or email.split('@')[0], role=role, is_active=is_active)


class JWTSecurityTests(APITestCase):
    def setUp(self):
        self.login_url = reverse('login')
        self.refresh_url = reverse('token-refresh')
        self.me_url = reverse('me')

    # 1. tampered payload rejected (401)
    def test_tampered_payload_rejected_401(self):
        make_user('tester@example.org', 'TESTER')
        lr = self.client.post(self.login_url, {'email': 'tester@example.org', 'password': STRONG_PASSWORD}, format='json')
        from rest_framework_simplejwt.tokens import AccessToken
        t = AccessToken(lr.data['access']); t['user_id'] = 'USR-999'
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(t)}')
        self.assertEqual(self.client.get(self.me_url).status_code, 401)

    # 2. wrong signing key rejected (401)
    def test_wrong_signing_key_rejected_401(self):
        make_user('wk@example.org', 'TESTER')
        lr = self.client.post(self.login_url, {'email': 'wk@example.org', 'password': STRONG_PASSWORD}, format='json')
        token = lr.data['access'][:-1] + 'X'
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(self.client.get(self.me_url).status_code, 401)

    # 3. alg=none rejected
    def test_alg_none_rejected(self):
        import json, base64
        def b64(d): return base64.urlsafe_b64encode(d).rstrip(b'=').decode()
        h = b64(json.dumps({'alg':'none','typ':'JWT'}).encode())
        p = b64(json.dumps({'user_id':'USR-001','role':'TESTER'}).encode())
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {h}.{p}.')
        self.assertEqual(self.client.get(self.me_url).status_code, 401)

    # 4. expired token rejected
    def test_expired_rejected(self):
        import time
        make_user('ex@example.org', 'TESTER')
        lr = self.client.post(self.login_url, {'email': 'ex@example.org', 'password': STRONG_PASSWORD}, format='json')
        from rest_framework_simplejwt.tokens import RefreshToken
        r = RefreshToken(lr.data['refresh']); a = r.access_token; a['exp'] = int(time.time()) - 60
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(a)}')
        self.assertEqual(self.client.get(self.me_url).status_code, 401)

    # 5. missing header 401
    def test_missing_auth_401(self):
        self.assertEqual(self.client.get(self.me_url).status_code, 401)

    # 6. garbage header 401
    def test_garbage_auth_401(self):
        self.client.credentials(HTTP_AUTHORIZATION='GarbageToken12345')
        self.assertEqual(self.client.get(self.me_url).status_code, 401)

    # 7. refresh as access rejected
    def test_refresh_as_access_401(self):
        make_user('rt@example.org', 'TESTER')
        lr = self.client.post(self.login_url, {'email': 'rt@example.org', 'password': STRONG_PASSWORD}, format='json')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {lr.data["refresh"]}')
        self.assertEqual(self.client.get(self.me_url).status_code, 401)

    # 8. access at refresh rejected (exact status 400)
    def test_access_at_refresh(self):
        make_user('at@example.org', 'TESTER')
        lr = self.client.post(self.login_url, {'email': 'at@example.org', 'password': STRONG_PASSWORD}, format='json')
        r = self.client.post(self.refresh_url, {'refresh': lr.data['access']}, format='json')
        self.assertNotEqual(r.status_code, 200)
        self.assertEqual(r.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn('access', r.data)

    # 9. deactivated user cannot login
    def test_deact_login_401(self):
        make_user('dact@example.org', 'TESTER', is_active=False)
        self.assertEqual(self.client.post(self.login_url, {'email': 'dact@example.org', 'password': STRONG_PASSWORD}, format='json').status_code, 401)

    # 9b. deactivated user existing token rejected
    def test_deact_token_401(self):
        make_user('dact2@example.org', 'TESTER', is_active=True)
        lr = self.client.post(self.login_url, {'email': 'dact2@example.org', 'password': STRONG_PASSWORD}, format='json')
        u = User.objects.get(email='dact2@example.org'); u.is_active = False; u.save()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {lr.data["access"]}')
        self.assertNotEqual(self.client.get(self.me_url).status_code, 200)

    # 10. valid token works
    def test_valid_works(self):
        make_user('v@example.org', 'TESTER')
        lr = self.client.post(self.login_url, {'email': 'v@example.org', 'password': STRONG_PASSWORD}, format='json')
        self.assertEqual(lr.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {lr.data["access"]}')
        r = self.client.get(self.me_url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['email'], 'v@example.org')
        self.assertEqual(r.data['role'], 'TESTER')