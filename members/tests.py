from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from .models import Member
from .forms import MemberForm


class MemberModelTests(TestCase):
	def test_member_id_auto_generated(self):
		m = Member.objects.create(name="Alice")
		self.assertIsNotNone(m.member_id)
		self.assertTrue(m.member_id.startswith('MEM'))

	def test_member_id_prefix_uses_full_pk(self):
		for _ in range(100):
			Member.objects.create(name="Seed")

		member = Member.objects.create(name="LargeId")
		self.assertTrue(member.member_id.startswith(f"MEM{str(member.pk).zfill(2)}"))

	def test_multiple_members_get_unique_ids(self):
		a = Member.objects.create(name="A")
		b = Member.objects.create(name="B")
		self.assertNotEqual(a.member_id, b.member_id)


class MemberRoleFormTests(TestCase):
	def test_superadmin_sees_librarian_role_option(self):
		superuser = User.objects.create_superuser(username='admin', email='admin@example.com', password='pass')
		form = MemberForm(current_user=superuser)
		self.assertIn(('LIBRARIAN', 'Librarian'), form.fields['role'].choices)

	def test_librarian_sees_librarian_role_option(self):
		librarian_user = User.objects.create_user(username='lib', email='lib@example.com', password='pass')
		Member.objects.create(user=librarian_user, role=Member.UserRole.LIBRARIAN, name='Lib')
		form = MemberForm(current_user=librarian_user)
		self.assertIn(('LIBRARIAN', 'Librarian'), form.fields['role'].choices)

	def test_regular_member_does_not_see_librarian_role_option(self):
		member_user = User.objects.create_user(username='member', email='member@example.com', password='pass')
		Member.objects.create(user=member_user, role=Member.UserRole.MEMBER, name='Member')
		form = MemberForm(current_user=member_user)
		self.assertNotIn(('LIBRARIAN', 'Librarian'), form.fields['role'].choices)

	def test_regular_member_cannot_submit_librarian_role(self):
		member_user = User.objects.create_user(username='member2', email='member2@example.com', password='pass')
		Member.objects.create(user=member_user, role=Member.UserRole.MEMBER, name='Member Two')
		form = MemberForm(
			data={
				'name': 'New Staff',
				'email': 'staff@example.com',
				'phone_number': '1234567890',
				'address': '1 Main Street',
				'membership_date': '2026-01-01',
				'role': Member.UserRole.LIBRARIAN,
			},
			current_user=member_user,
		)
		self.assertFalse(form.is_valid())
		self.assertIn('role', form.errors)


class MemberEditViewTests(TestCase):
	def test_librarian_can_update_member_role_on_edit_page(self):
		librarian_user = User.objects.create_user(username='libedit', email='libedit@example.com', password='pass')
		Member.objects.create(user=librarian_user, role=Member.UserRole.LIBRARIAN, name='Librarian Editor', member_id='MEMEDIT')
		member = Member.objects.create(name='Member To Promote', email='member@example.com', role=Member.UserRole.MEMBER)
		self.client.force_login(librarian_user)

		response = self.client.post(
			reverse('members-edit', kwargs={'pk': member.pk}),
			{
				'name': 'Member To Promote',
				'email': 'member@example.com',
				'phone_number': '1234567890',
				'address': '1 Main Street',
				'membership_date': '2026-01-01',
				'role': Member.UserRole.LIBRARIAN,
			},
			follow=False,
		)

		self.assertEqual(response.status_code, 302)
		member.refresh_from_db()
		self.assertEqual(member.role, Member.UserRole.LIBRARIAN)


class MemberListViewTests(TestCase):
	def setUp(self):
		# create and authenticate a test user so login_required views work
		user = User.objects.create_user(username='testuser', email='test@example.com', password='pass')
		self.client.force_login(user)

	def test_regular_user_cannot_access_members_list(self):
		response = self.client.get(reverse('members-list'))
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, '/')

	def test_members_list_displays_requested_columns(self):
		librarian_user = User.objects.create_user(username='liblist', email='liblist@example.com', password='pass')
		Member.objects.create(user=librarian_user, role=Member.UserRole.LIBRARIAN, name='Librarian List', member_id='MEMLIB')
		self.client.force_login(librarian_user)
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
		librarian_user = User.objects.create_user(username='libfilter', email='libfilter@example.com', password='pass')
		Member.objects.create(user=librarian_user, role=Member.UserRole.LIBRARIAN, name='Librarian Filter', member_id='MEMFIL')
		self.client.force_login(librarian_user)
		Member.objects.create(name="Libby", role='LIBRARIAN')
		Member.objects.create(name="Manny", role='MEMBER')

		# filter for librarians only
		response = self.client.get(reverse('members-list') + '?role=LIBRARIAN')
		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Libby')
		self.assertNotContains(response, 'Manny')
