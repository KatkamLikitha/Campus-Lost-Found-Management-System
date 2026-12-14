from io import BytesIO

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from .admin import ClaimAdmin, ItemAdmin
from .forms import ItemForm
from .models import Claim, Item, Student


class ReportRegistrationFlowTests(TestCase):
    def test_home_search_is_above_recent_items(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        recent_section = response.content.index(b'class="recent-section container"')
        search_form = response.content.index(b'class="filter-search recent-search"')
        recent_heading = response.content.index(b'<h2>Recent Items</h2>')
        self.assertLess(recent_section, search_form)
        self.assertLess(search_form, recent_heading)

    def test_home_search_shows_matching_items_without_opening_browse_page(self):
        student = Student.objects.create(
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-001',
        )
        Item.objects.create(
            student=student,
            item_name='Blue Wallet',
            category='Wallet',
            description='A blue leather wallet',
            location='Campus Library',
            item_date='2026-11-05',
            item_type='Lost',
        )

        response = self.client.get(reverse('home'), {'q': 'Blue Wallet'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.request['PATH_INFO'], reverse('home'))
        self.assertEqual(response.context['query'], 'Blue Wallet')
        self.assertContains(response, 'Blue Wallet')
        self.assertContains(response, 'Search Results')
        self.assertNotContains(response, 'Results for "Blue Wallet"')

    def test_home_search_shows_item_not_found_for_no_matches(self):
        response = self.client.get(reverse('home'), {'q': 'Unknown Backpack'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.request['PATH_INFO'], reverse('home'))
        self.assertContains(response, '<h3>Item not found</h3>')
        self.assertContains(response, 'No item matching "Unknown Backpack"')

    def test_category_choices_are_grouped_for_reporting(self):
        category_field = ItemForm().fields['category']

        choices = list(category_field.choices)
        self.assertEqual(choices[1][0], 'Devices')
        self.assertIn(('Electronics', 'Electronics'), choices[1][1])
        self.assertEqual(choices[2][0], 'Books & Stationery')
        self.assertIn(('Books', 'Books'), choices[2][1])
        self.assertIn(('Stationery', 'Stationery'), choices[2][1])

    def test_item_list_category_filter_renders_grouped_choices(self):
        response = self.client.get(reverse('item_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<optgroup label="Devices">')
        self.assertContains(response, '<option value="Electronics"')
        self.assertContains(response, '<optgroup label="Books &amp; Stationery">')

    def test_item_search_shows_item_not_found_for_no_matches(self):
        response = self.client.get(reverse('item_list'), {'q': 'Unknown Backpack'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<h3>Item not found</h3>')
        self.assertContains(response, 'No item matching "Unknown Backpack"')

    def test_report_requires_student_registration(self):
        response = self.client.get(
            reverse('report_item'),
            {'type': 'Found'}
        )

        self.assertRedirects(
            response,
            f"{reverse('register_student')}?type=Found",
            fetch_redirect_response=False
        )

    def test_staff_cannot_report_or_claim_items(self):
        staff_user = get_user_model().objects.create_user(
            username='staff-user',
            password='StrongPass123!',
            is_staff=True,
        )
        student = Student.objects.create(
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-001',
        )
        item = Item.objects.create(
            student=student,
            item_name='Blue Notebook',
            category='Books',
            description='A blue notebook',
            location='Library',
            item_date='2026-11-05',
            item_type='Found',
        )
        self.client.force_login(staff_user)

        report_response = self.client.get(reverse('report_item'))
        claim_response = self.client.get(reverse('claim_item', args=[item.pk]))

        self.assertRedirects(
            report_response,
            reverse('access_denied'),
            fetch_redirect_response=False,
        )
        self.assertRedirects(
            claim_response,
            reverse('access_denied'),
            fetch_redirect_response=False,
        )
        item_list_response = self.client.get(reverse('item_list'))
        self.assertNotContains(item_list_response, 'Claim Item')
        self.assertNotContains(item_list_response, 'href="/report/"')

    def test_registration_redirects_to_login_and_registered_student_can_report_after_login(self):
        password = 'StrongPass123!'
        response = self.client.post(
            f"{reverse('register_student')}?type=Found",
            {
                'name': 'Alex Student',
                'email': 'alex@example.com',
                'mobile': '1234567890',
                'department': 'Engineering',
                'roll_number': 'STU-001',
                'password': password,
                'confirm_password': password,
            }
        )

        self.assertRedirects(
            response,
            reverse('login'),
            fetch_redirect_response=False
        )

        student = Student.objects.get(roll_number='STU-001')
        user = student.user
        self.assertIsNotNone(user)
        self.client.login(username=user.username, password=password)

        image_buffer = BytesIO()
        Image.new('RGB', (2, 2), color='blue').save(image_buffer, format='PNG')
        report_response = self.client.post(
            reverse('report_item'),
            {
                'item_name': 'Blue Notebook',
                'image': SimpleUploadedFile(
                    'blue-notebook.png',
                    image_buffer.getvalue(),
                    content_type='image/png',
                ),
                'description': 'A blue notebook with a name written inside.',
                'category': 'Books',
                'color': 'Blue',
                'brand': '',
                'condition': 'Good',
                'identifying_features': 'Name written inside',
                'location': 'Library',
                'exact_spot': 'Reading room',
                'item_date': '2026-11-05',
                'item_type': 'Found',
                'additional_notes': '',
            }
        )

        self.assertRedirects(
            report_response,
            reverse('item_list'),
            fetch_redirect_response=False
        )
        item = Item.objects.get(item_name='Blue Notebook')
        self.assertEqual(item.student, student)
        self.assertEqual(item.image.name, 'items/blue-notebook.png')
        self.addCleanup(item.image.delete, save=False)

        home_response = self.client.get(reverse('home'))
        self.assertContains(
            home_response,
            f'<img class="item-photo" src="{item.image.url}" alt="Blue Notebook">',
            html=True,
        )
        item_list_response = self.client.get(reverse('item_list'))
        self.assertContains(item_list_response, item.image.url)
        detail_response = self.client.get(reverse('item_detail', args=[item.pk]))
        self.assertContains(
            detail_response,
            f'<img src="{item.image.url}" alt="Blue Notebook">',
            html=True,
        )
    def test_student_can_add_an_image_when_editing_an_item(self):
        user = get_user_model().objects.create_user(
            username='alex',
            password='StrongPass123!',
        )
        student = Student.objects.create(
            user=user,
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-001',
        )
        item = Item.objects.create(
            student=student,
            item_name='Blue Notebook',
            category='Books',
            description='A blue notebook.',
            location='Library',
            item_date='2026-11-05',
            item_type='Found',
        )
        self.client.force_login(user)

        image_buffer = BytesIO()
        Image.new('RGB', (2, 2), color='blue').save(image_buffer, format='PNG')
        response = self.client.post(
            reverse('edit_item', args=[item.pk]),
            {
                'item_name': item.item_name,
                'description': item.description,
                'category': item.category,
                'color': '',
                'brand': '',
                'condition': '',
                'identifying_features': '',
                'location': item.location,
                'exact_spot': '',
                'item_date': '2026-11-05',
                'item_type': item.item_type,
                'additional_notes': '',
                'image': SimpleUploadedFile(
                    'edited-notebook.png',
                    image_buffer.getvalue(),
                    content_type='image/png',
                ),
            },
        )

        self.assertRedirects(
            response,
            reverse('item_detail', args=[item.pk]),
            fetch_redirect_response=False,
        )
        item.refresh_from_db()
        self.assertEqual(item.image.name, 'items/edited-notebook.png')
        self.addCleanup(item.image.delete, save=False)

    def test_registered_student_can_open_report_with_requested_type(self):
        user = get_user_model().objects.create_user(
            username='alex',
            password='StrongPass123!',
        )
        student = Student.objects.create(
            user=user,
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-001',
        )
        self.client.force_login(user)

        response = self.client.get(
            reverse('report_item'),
            {'type': 'Lost'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'enctype="multipart/form-data"')
        self.assertEqual(
            response.context['form']['item_type'].value(),
            'Lost'
        )


class StudentLoginTests(TestCase):
    def test_login_heading_matches_the_requested_portal(self):
        student_response = self.client.get(reverse('login'))
        admin_response = self.client.get(
            reverse('login'),
            {'next': reverse('admin_dashboard')},
        )

        self.assertContains(student_response, '<h1>Student Login</h1>')
        self.assertNotContains(student_response, '<h1>Admin Login</h1>')
        self.assertContains(admin_response, '<h1>Admin Login</h1>')
        self.assertNotContains(admin_response, '<h1>Student Login</h1>')

    def test_student_can_log_in_with_email(self):
        user = get_user_model().objects.create_user(
            username='alex',
            email='alex@example.com',
            password='StrongPass123!',
        )
        Student.objects.create(
            user=user,
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='23S45A0506',
        )

        response = self.client.post(
            reverse('login'),
            {
                'username_or_email': 'ALEX@example.com',
                'password': 'StrongPass123!',
            }
        )

        self.assertRedirects(
            response,
            reverse('dashboard'),
            fetch_redirect_response=False
        )
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_staff_login_redirects_to_admin_panel(self):
        user = get_user_model().objects.create_user(
            username='panel-admin',
            password='StrongPass123!',
            is_staff=True,
        )

        response = self.client.post(
            reverse('login'),
            {
                'username_or_email': 'panel-admin',
                'password': 'StrongPass123!',
            }
        )

        self.assertRedirects(
            response,
            reverse('admin_dashboard'),
            fetch_redirect_response=False,
        )
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)


class ProfilePageTests(TestCase):
    def test_profile_page_renders_student_details_and_actions(self):
        user = get_user_model().objects.create_user(
            username='alex',
            password='StrongPass123!',
        )
        Student.objects.create(
            user=user,
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-001',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Alex Student')
        self.assertContains(response, 'Email address')
        self.assertContains(response, 'profile-details')
        self.assertContains(response, reverse('report_item'))


class ClaimPageTests(TestCase):
    def test_claim_page_renders_item_summary_and_styled_form(self):
        user = get_user_model().objects.create_user(
            username='alex',
            password='StrongPass123!',
        )
        student = Student.objects.create(
            user=user,
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-001',
        )
        item = Item.objects.create(
            student=student,
            item_name='Blue Notebook',
            category='Books',
            description='A blue notebook',
            location='Library',
            item_date='2026-11-05',
            item_type='Lost',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('claim_item', args=[item.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'claim-layout')
        self.assertContains(response, 'Blue Notebook')
        self.assertContains(response, 'claim_description')
        self.assertContains(response, 'contact_number')

    def test_claim_submission_marks_item_pending_and_blocks_later_claims(self):
        user = get_user_model().objects.create_user(
            username='alex',
            password='StrongPass123!',
        )
        student = Student.objects.create(
            user=user,
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-001',
        )
        item = Item.objects.create(
            student=student,
            item_name='Blue Notebook',
            category='Books',
            description='A blue notebook',
            location='Library',
            item_date='2026-11-05',
            item_type='Found',
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse('claim_item', args=[item.pk]),
            {
                'claim_description': 'My name is written inside.',
                'contact_number': '1234567890',
            },
        )

        self.assertRedirects(
            response,
            reverse('my_claims'),
            fetch_redirect_response=False,
        )
        item.refresh_from_db()
        self.assertEqual(item.status, 'Claim Pending')
        self.assertEqual(Claim.objects.filter(item=item).count(), 1)

        second_user = get_user_model().objects.create_user(
            username='jordan',
            password='StrongPass123!',
        )
        Student.objects.create(
            user=second_user,
            name='Jordan Student',
            email='jordan@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-002',
        )
        self.client.force_login(second_user)

        response = self.client.post(
            reverse('claim_item', args=[item.pk]),
            {
                'claim_description': 'I believe this is mine.',
                'contact_number': '0987654321',
            },
        )

        self.assertRedirects(
            response,
            reverse('item_detail', args=[item.pk]),
            fetch_redirect_response=False,
        )
        self.assertEqual(Claim.objects.filter(item=item).count(), 1)


class AdminPanelTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username='panel-admin',
            password='StrongPass123!',
            is_staff=True,
        )
        self.client.force_login(self.admin)
        self.student = Student.objects.create(
            name='Taylor Student',
            email='taylor@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='ENG-100',
        )
        self.item = Item.objects.create(
            student=self.student,
            item_name='Silver Laptop',
            category='Laptop',
            description='Silver laptop with a blue sticker',
            location='Campus Library',
            item_date='2026-11-05',
            item_type='Found',
        )
        self.claim = Claim.objects.create(
            student=self.student,
            item=self.item,
            claim_description='Blue sticker on the lid is mine.',
            contact_number='1234567890',
        )

    def test_dashboard_uses_live_counts_and_links_to_admin_pages(self):
        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_students'], 1)
        self.assertEqual(response.context['total_items'], 1)
        self.assertEqual(response.context['found_items'], 1)
        self.assertEqual(response.context['pending_claims'], 1)
        self.assertContains(response, reverse('admin_students'))
        self.assertContains(response, reverse('admin_analytics'))

    def test_student_items_claims_and_analytics_pages_render(self):
        urls = [
            reverse('admin_students') + '?q=Taylor',
            reverse('admin_student_detail', args=[self.student.pk]),
            reverse('admin_items') + '?type=Found&status=Available',
            reverse('admin_item_detail', args=[self.item.pk]),
            reverse('admin_claims'),
            reverse('admin_claims_status', args=['Approved']),
            reverse('admin_claim_detail', args=[self.claim.pk]),
            reverse('admin_search') + '?q=Silver',
            reverse('admin_analytics'),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_analytics_charts_show_live_item_and_claim_counts(self):
        lost_item = Item.objects.create(
            student=self.student,
            item_name='Lost Wallet',
            category='Wallet',
            description='Brown leather wallet',
            location='Student Center',
            item_date='2026-11-05',
            item_type='Lost',
        )
        for status in ('Approved', 'Rejected'):
            Claim.objects.create(
                student=self.student,
                item=lost_item,
                claim_description=f'{status} claim',
                contact_number='1234567890',
                status=status,
            )

        response = self.client.get(reverse('admin_analytics'))

        self.assertEqual(response.context['total_items'], 2)
        self.assertEqual(response.context['lost_items'], 1)
        self.assertEqual(response.context['found_items'], 1)
        self.assertEqual(response.context['claim_total'], 3)
        self.assertEqual(response.context['claim_counts']['Pending'], 1)
        self.assertEqual(response.context['claim_counts']['Approved'], 1)
        self.assertEqual(response.context['claim_counts']['Rejected'], 1)
        self.assertEqual(len(response.context['monthly_items']), 6)
        self.assertEqual(
            sum(month['lost'] + month['found'] for month in response.context['monthly_items']),
            2,
        )
        self.assertContains(response, 'Lost vs. found')
        self.assertContains(response, 'Monthly item reports')
        self.assertNotContains(response, 'Chart.js')

    def test_admin_item_delete_is_post_only_and_removes_related_claims(self):
        url = reverse('admin_delete_item', args=[self.item.pk])

        self.assertEqual(self.client.get(url).status_code, 405)
        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('admin_items'),
            fetch_redirect_response=False,
        )
        self.assertFalse(Item.objects.filter(pk=self.item.pk).exists())
        self.assertFalse(Claim.objects.filter(pk=self.claim.pk).exists())

    def test_non_staff_cannot_access_admin_panel(self):
        self.client.logout()
        student_user = get_user_model().objects.create_user(
            username='regular-student',
            password='StrongPass123!',
        )
        self.client.force_login(student_user)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('admin_dashboard')}",
            fetch_redirect_response=False,
        )

    def test_admin_panel_link_uses_custom_login_and_opens_custom_panel(self):
        self.client.logout()
        home_response = self.client.get(reverse('home'))
        self.assertContains(
            home_response,
            f'href="{reverse("admin_dashboard")}"',
        )

        panel_url = reverse('admin_dashboard')
        login_redirect = self.client.get(panel_url)
        self.assertRedirects(
            login_redirect,
            f"{reverse('login')}?next={panel_url}",
            fetch_redirect_response=False,
        )

        password = 'StrongPass123!'
        get_user_model().objects.create_user(
            username='panel-staff',
            password=password,
            is_staff=True,
        )
        response = self.client.post(
            login_redirect.url,
            {
                'username_or_email': 'panel-staff',
                'password': password,
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.request['PATH_INFO'], panel_url)
        self.assertContains(response, 'STAFF / ADMIN CONSOLE')

    def test_superuser_can_access_the_same_custom_admin_panel_as_staff(self):
        superuser = get_user_model().objects.create_superuser(
            username='root-admin',
            email='root@example.com',
            password='StrongPass123!',
        )
        self.client.force_login(superuser)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 200)


class AdminClaimApprovalTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username='admin',
            password='test-password',
            is_staff=True,
        )
        self.client.force_login(self.admin)
        self.student = Student.objects.create(
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-001',
        )
        self.item = Item.objects.create(
            student=self.student,
            item_name='Blue Notebook',
            category='Books',
            description='Blue notebook',
            location='Library',
            item_date='2026-11-05',
            item_type='Lost',
            status='Claim Pending',
        )

    def create_claim(self, roll_number, email):
        student = Student.objects.create(
            name=f'Student {roll_number}',
            email=email,
            mobile='1234567890',
            department='Engineering',
            roll_number=roll_number,
        )
        return Claim.objects.create(
            student=student,
            item=self.item,
            claim_description='This is my item.',
            contact_number='1234567890',
        )

    def test_staff_can_review_pending_claims(self):
        claim = self.create_claim('STU-002', 'second@example.com')

        response = self.client.get(reverse('admin_claims'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, claim.claim_description)
        self.assertContains(
            response,
            reverse('update_claim', args=[claim.pk])
        )

    def test_approval_returns_item_and_rejects_other_pending_claims(self):
        claim = self.create_claim('STU-002', 'second@example.com')
        other_claim = self.create_claim('STU-003', 'third@example.com')

        response = self.client.post(
            reverse('update_claim', args=[claim.pk]),
            {'action': 'approve'}
        )

        self.assertRedirects(
            response,
            reverse('admin_claims'),
            fetch_redirect_response=False
        )
        claim.refresh_from_db()
        other_claim.refresh_from_db()
        self.item.refresh_from_db()
        self.assertEqual(claim.status, 'Approved')
        self.assertIsNotNone(claim.reviewed_at)
        self.assertEqual(other_claim.status, 'Rejected')
        self.assertIsNotNone(other_claim.reviewed_at)
        self.assertEqual(self.item.status, 'Returned')

    def test_rejection_does_not_change_item_status(self):
        claim = self.create_claim('STU-002', 'second@example.com')

        self.client.post(
            reverse('update_claim', args=[claim.pk]),
            {'action': 'reject'}
        )

        claim.refresh_from_db()
        self.item.refresh_from_db()
        self.assertEqual(claim.status, 'Rejected')
        self.assertIsNotNone(claim.reviewed_at)
        self.assertEqual(self.item.status, 'Available')

    def test_processed_claim_cannot_be_processed_again(self):
        claim = self.create_claim('STU-002', 'second@example.com')
        claim.status = 'Approved'
        claim.save(update_fields=['status'])
        self.item.status = 'Returned'
        self.item.save(update_fields=['status'])

        self.client.post(
            reverse('update_claim', args=[claim.pk]),
            {'action': 'reject'}
        )

        claim.refresh_from_db()
        self.item.refresh_from_db()
        self.assertEqual(claim.status, 'Approved')
        self.assertEqual(self.item.status, 'Returned')

    def test_non_staff_cannot_review_claims(self):
        self.client.logout()
        get_user_model().objects.create_user(
            username='student-user',
            password='test-password',
        )
        self.client.login(username='student-user', password='test-password')

        response = self.client.get(reverse('admin_claims'))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('admin_claims')}",
            fetch_redirect_response=False,
        )


class DjangoAdminApprovalBoundaryTests(TestCase):
    def setUp(self):
        admin_user = get_user_model().objects.create_superuser(
            username='django-admin',
            email='admin@example.com',
            password='StrongPass123!',
        )
        self.client.force_login(admin_user)
        student = Student.objects.create(
            name='Alex Student',
            email='alex@example.com',
            mobile='1234567890',
            department='Engineering',
            roll_number='STU-001',
        )
        self.item = Item.objects.create(
            student=student,
            item_name='Blue Notebook',
            category='Books',
            description='Blue notebook',
            location='Library',
            item_date='2026-11-05',
            item_type='Found',
            status='Claim Pending',
        )
        self.claim = Claim.objects.create(
            student=student,
            item=self.item,
            claim_description='This is my item.',
            contact_number='1234567890',
        )

    def test_claim_approval_is_only_available_in_custom_html_admin_panel(self):
        django_admin_response = self.client.get(
            reverse('admin:report_claim_changelist')
        )

        self.assertEqual(django_admin_response.status_code, 200)
        self.assertNotContains(django_admin_response, 'Approve Selected Claims')
        self.assertNotContains(django_admin_response, 'Reject Selected Claims')
        self.assertIn('status', ClaimAdmin.readonly_fields)
        self.assertIn('reviewed_at', ClaimAdmin.readonly_fields)
        self.assertIn('status', ItemAdmin.readonly_fields)

        claim_change_response = self.client.get(
            reverse('admin:report_claim_change', args=[self.claim.pk])
        )
        self.assertEqual(claim_change_response.status_code, 200)
        self.assertNotContains(claim_change_response, '<select name="status"')

        custom_admin_response = self.client.get(reverse('admin_claims'))
        self.assertEqual(custom_admin_response.status_code, 200)
        self.assertContains(custom_admin_response, 'Approve')
        self.assertContains(custom_admin_response, 'Reject')

