from datetime import date

from django.test import TestCase
from django.urls import reverse

from .models import Member


class MemberModelTests(TestCase):
	def test_member_id_auto_generated(self):
		m = Member.objects.create(name="Alice")
		self.assertIsNotNone(m.member_id)
		self.assertTrue(m.member_id.startswith('MEM'))

	def test_multiple_members_get_unique_ids(self):
		a = Member.objects.create(name="A")
		b = Member.objects.create(name="B")
		self.assertNotEqual(a.member_id, b.member_id)


class MemberListViewTests(TestCase):
	def test_members_list_displays_requested_columns(self):
		Member.objects.create(
			member_id="MEM99",
			name="Jane Doe",
			email="jane@example.com",
			phone_number="1234567890",
			address="1 Main Street",
			membership_date=date(2024, 1, 15),
		)

		response = self.client.get(reverse('members-list'))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Member ID')
		self.assertContains(response, 'Name')
		self.assertContains(response, 'Email')
		self.assertContains(response, 'Phone Number')
		self.assertContains(response, 'Address')
		self.assertContains(response, 'Membership Date')

	def test_members_list_role_filter(self):
		Member.objects.create(name="Libby", role='LIBRARIAN')
		Member.objects.create(name="Manny", role='MEMBER')

		# filter for librarians only
		response = self.client.get(reverse('members-list') + '?role=LIBRARIAN')
		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Libby')
		self.assertNotContains(response, 'Manny')
