from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from internships.models import InternshipRequest

User = get_user_model()
PW = 'Str0ng-Pass!42'


def make_user(username, group=None, **extra):
    user = User.objects.create_user(username=username, password=PW, **extra)
    if group:
        user.groups.add(Group.objects.get(name=group))
    return user


class CustomUserModelTests(TestCase):
    def test_auth_user_model_is_custom(self):
        self.assertEqual(User._meta.label, 'accounts.CustomUser')

    def test_extra_fields_and_str(self):
        u = make_user('s1', student_id='6501001', faculty='IT', first_name='A', last_name='B')
        self.assertEqual(u.student_id, '6501001')
        self.assertEqual(str(u), 's1 (A B)')
        self.assertEqual(str(make_user('nobody')), 'nobody (User)')

    def test_role_groups_exist(self):
        self.assertEqual(
            set(Group.objects.values_list('name', flat=True)),
            {'Student', 'Lecturer', 'Admin'},
        )


class AuthFlowTests(TestCase):
    def setUp(self):
        self.student = make_user('student', 'Student')

    def test_login_success_redirects_to_dashboard(self):
        r = self.client.post(reverse('login'), {'username': 'student', 'password': PW})
        self.assertRedirects(r, reverse('dashboard'))

    def test_login_failure_shows_error(self):
        r = self.client.post(reverse('login'), {'username': 'student', 'password': 'wrong'}, follow=True)
        self.assertContains(r, 'Invalid username or password.')

    def test_dashboard_requires_login(self):
        r = self.client.get(reverse('dashboard'))
        self.assertRedirects(r, f"{reverse('login')}?next={reverse('dashboard')}")

    def test_logout(self):
        self.client.force_login(self.student)
        r = self.client.post(reverse('logout'))
        self.assertRedirects(r, reverse('login'))
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 302)


class RBACTests(TestCase):
    def test_student_gets_403_on_lecturer_dashboard(self):
        self.client.force_login(make_user('student', 'Student'))
        r = self.client.get(reverse('lecturer_dashboard'))
        self.assertEqual(r.status_code, 403)
        self.assertContains(r, 'Access Denied', status_code=403)

    def test_lecturer_can_access(self):
        self.client.force_login(make_user('lect', 'Lecturer'))
        self.assertEqual(self.client.get(reverse('lecturer_dashboard')).status_code, 200)

    def test_superuser_can_access(self):
        self.client.force_login(User.objects.create_superuser('root', 'r@x.com', PW))
        self.assertEqual(self.client.get(reverse('lecturer_dashboard')).status_code, 200)


class ProfileTests(TestCase):  # Challenge A
    def test_redirects_when_anonymous(self):
        r = self.client.get(reverse('profile'))
        self.assertRedirects(r, f"{reverse('login')}?next={reverse('profile')}")

    def test_shows_user_fields_and_role(self):
        u = make_user('s1', 'Student', email='s1@uni.ac.th', student_id='6501001', faculty='IT')
        self.client.force_login(u)
        r = self.client.get(reverse('profile'))
        for text in ('s1', 's1@uni.ac.th', '6501001', 'IT', 'Student'):
            self.assertContains(r, text)


class RegistrationTests(TestCase):  # Challenge B
    def test_register_then_login(self):
        r = self.client.post(reverse('register'), {
            'username': 'newbie', 'first_name': 'New', 'last_name': 'Bie',
            'email': 'newbie@uni.ac.th', 'student_id': '6509999', 'faculty': 'IT',
            'password1': PW, 'password2': PW,
        })
        self.assertRedirects(r, reverse('login'))
        u = User.objects.get(username='newbie')
        self.assertEqual(u.student_id, '6509999')
        self.assertEqual(u.faculty, 'IT')
        self.assertTrue(u.is_student)
        self.assertTrue(self.client.login(username='newbie', password=PW))


class DynamicDashboardTests(TestCase):  # Challenge C
    def test_student_widgets(self):
        self.client.force_login(make_user('s', 'Student'))
        r = self.client.get(reverse('dashboard'))
        self.assertContains(r, 'My Requests')
        self.assertNotContains(r, 'Review Queue')
        self.assertNotContains(r, 'User Controls')

    def test_lecturer_widgets(self):
        self.client.force_login(make_user('l', 'Lecturer'))
        r = self.client.get(reverse('dashboard'))
        self.assertContains(r, 'Review Queue')
        self.assertNotContains(r, 'User Controls')
        self.assertNotContains(r, '<h2>My Requests</h2>', html=False)

    def test_admin_widgets(self):
        self.client.force_login(make_user('a', 'Admin', is_staff=True))
        r = self.client.get(reverse('dashboard'))
        self.assertContains(r, 'User Controls')
        self.assertNotContains(r, 'Review Queue')


class InternshipRequestTests(TestCase):  # Challenge D
    def setUp(self):
        self.student = make_user('s', 'Student', faculty='IT')
        self.other_student = make_user('s2', 'Student', faculty='Business')
        self.lecturer = make_user('l', 'Lecturer', faculty='IT')

    def test_student_creates_request(self):
        self.client.force_login(self.student)
        r = self.client.post(reverse('request_create'), {'company_name': 'Agoda', 'position': 'Dev Intern'})
        self.assertRedirects(r, reverse('my_requests'))
        req = InternshipRequest.objects.get()
        self.assertEqual((req.student, req.status), (self.student, 'PENDING'))

    def test_lecturer_cannot_create_request(self):
        self.client.force_login(self.lecturer)
        self.assertEqual(self.client.get(reverse('request_create')).status_code, 403)

    def test_student_cannot_approve(self):
        req = InternshipRequest.objects.create(student=self.student, company_name='X', position='Y')
        self.client.force_login(self.student)
        r = self.client.post(reverse('request_decide', args=[req.pk]), {'decision': 'approve'})
        self.assertEqual(r.status_code, 403)
        req.refresh_from_db()
        self.assertEqual(req.status, 'PENDING')

    def test_lecturer_approves_and_rejects(self):
        a = InternshipRequest.objects.create(student=self.student, company_name='A', position='P')
        b = InternshipRequest.objects.create(student=self.student, company_name='B', position='P')
        self.client.force_login(self.lecturer)
        self.client.post(reverse('request_decide', args=[a.pk]), {'decision': 'approve', 'comment': 'Good fit'})
        self.client.post(reverse('request_decide', args=[b.pk]), {'decision': 'reject'})
        a.refresh_from_db(); b.refresh_from_db()
        self.assertEqual((a.status, a.reviewed_by, a.review_comment), ('APPROVED', self.lecturer, 'Good fit'))
        self.assertEqual(b.status, 'REJECTED')

    def test_lecturer_only_sees_own_faculty(self):
        InternshipRequest.objects.create(student=self.student, company_name='IT-Co', position='P')
        other = InternshipRequest.objects.create(student=self.other_student, company_name='Biz-Co', position='P')
        self.client.force_login(self.lecturer)
        r = self.client.get(reverse('review_queue'))
        self.assertContains(r, 'IT-Co')
        self.assertNotContains(r, 'Biz-Co')
        r = self.client.post(reverse('request_decide', args=[other.pk]), {'decision': 'approve'})
        self.assertEqual(r.status_code, 404)

    def test_students_only_see_own_requests(self):
        InternshipRequest.objects.create(student=self.other_student, company_name='Secret-Co', position='P')
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(reverse('my_requests')), 'Secret-Co')

    def test_admin_manages_all_records_in_admin_site(self):
        InternshipRequest.objects.create(student=self.student, company_name='A', position='P')
        self.client.force_login(User.objects.create_superuser('root', 'r@x.com', PW))
        r = self.client.get(reverse('admin:internships_internshiprequest_changelist'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get(reverse('admin:accounts_customuser_changelist')).status_code, 200)
