from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    student_id = models.CharField(max_length=10, blank=True, null=True)
    faculty = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.username} ({self.get_full_name() or 'User'})"

    def in_group(self, name):
        return self.groups.filter(name=name).exists()

    @property
    def is_admin_role(self):
        return self.is_superuser or self.in_group('Admin')

    @property
    def is_lecturer(self):
        return self.in_group('Lecturer')

    @property
    def is_student(self):
        return self.in_group('Student')

    @property
    def role(self):
        """Primary role used for dashboards and the profile page."""
        if self.is_admin_role:
            return 'Admin'
        if self.is_lecturer:
            return 'Lecturer'
        if self.is_student:
            return 'Student'
        return 'No role assigned'
