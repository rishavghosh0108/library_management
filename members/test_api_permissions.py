from rest_framework.test import APITestCase, APIClient
from django.contrib.auth.models import User

from .models import Member


class MemberAPIPermissionsTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='apiuser', password='pass')
        Member.objects.create(
            member_id="MEM100",
            name="John Doe",
            email="john@example.com",
            phone_number="555-0100",
            address="100 Main St",
        )

    def test_members_api_is_not_directly_exposed(self):
        """The members API should not be publicly exposed via DRF routes."""
        resp = self.client.get('/api/members/')
        self.assertEqual(resp.status_code, 404)

    def test_authenticated_users_still_cannot_hit_members_api_route(self):
        """Even authenticated users should not reach the members API via direct DRF routing."""
        logged_in = self.client.login(username='apiuser', password='pass')
        self.assertTrue(logged_in)
        resp = self.client.get('/api/members/')
        self.assertEqual(resp.status_code, 404)
