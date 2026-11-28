"""Create demo accounts + sample requests for testing and lab screenshots.

Usage:  python manage.py seed_demo [--password <pw>]
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from internships.models import InternshipRequest

DEMO_USERS = [
    # username,   first,     last,       role,       student_id,  faculty
    ('student1', 'Somchai', 'Jaidee', 'Student', '6501001', 'Information Technology'),
    ('student2', 'Malee', 'Srisuk', 'Student', '6501002', 'Information Technology'),
    ('student3', 'Anan', 'Wongsa', 'Student', '6502001', 'Business Administration'),
    ('lecturer1', 'Dr. Niran', 'Chaiyo', 'Lecturer', None, 'Information Technology'),
    ('staff1', 'Pim', 'Rattana', 'Admin', None, None),
]

DEMO_REQUESTS = [
    ('student1', 'Agoda', 'Junior Backend Developer', 'PENDING'),
    ('student1', 'SCB TechX', 'Data Analyst Intern', 'APPROVED'),
    ('student2', 'LINE Thailand', 'Frontend Intern', 'PENDING'),
    ('student3', 'Central Group', 'Marketing Intern', 'PENDING'),
]


class Command(BaseCommand):
    help = 'Create demo users (one per role) and sample internship requests.'

    def add_arguments(self, parser):
        parser.add_argument('--password', default='Demo@12345', help='Password for all demo users')

    def handle(self, *args, password, **options):
        User = get_user_model()
        for username, first, last, role, sid, faculty in DEMO_USERS:
            user, created = User.objects.get_or_create(username=username, defaults={
                'first_name': first, 'last_name': last, 'email': f'{username}@example.com',
                'student_id': sid, 'faculty': faculty,
                'is_staff': role == 'Admin',
            })
            if created:
                user.set_password(password)
                user.save()
            group, _ = Group.objects.get_or_create(name=role)
            user.groups.add(group)
            if role == 'Admin':
                # Staff role: let them manage users, groups and requests in /admin/
                from django.contrib.auth.models import Permission
                perms = Permission.objects.filter(content_type__app_label__in=['accounts', 'auth', 'internships'])
                group.permissions.set(perms)
            self.stdout.write(f"{'created' if created else 'exists '}  {username:<10} {role}")

        lecturer = User.objects.get(username='lecturer1')
        for username, company, position, status in DEMO_REQUESTS:
            student = User.objects.get(username=username)
            InternshipRequest.objects.get_or_create(
                student=student, company_name=company, position=position,
                defaults={'status': status, 'reviewed_by': lecturer if status != 'PENDING' else None},
            )
        self.stdout.write(self.style.SUCCESS(f'Done. Demo password: {password}'))
