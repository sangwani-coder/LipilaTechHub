from unittest.mock import Mock

from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory, TestCase

from commanddesk.admin import (
    JobPositionAdmin,
    activate_job_positions,
    deactivate_job_positions,
)
from commanddesk.models import JobPosition


class JobPositionStatusTests(TestCase):
    def setUp(self):
        self.position = JobPosition.objects.create(
            title="Software Engineer",
            department="Engineering",
            location="Kitwe",
            job_type="Full-time",
            commitment="Permanent",
            start_date="Immediately",
            compensation="Competitive",
        )

    def test_activate_and_deactivate_persist_status(self):
        self.position.deactivate()
        self.position.refresh_from_db()
        self.assertFalse(self.position.is_active)

        self.position.activate()
        self.position.refresh_from_db()
        self.assertTrue(self.position.is_active)

    def test_admin_actions_set_status_for_selected_positions(self):
        inactive_position = JobPosition.objects.create(
            title="Product Designer",
            department="Design",
            location="Kitwe",
            job_type="Full-time",
            commitment="Permanent",
            start_date="Immediately",
            compensation="Competitive",
            is_active=False,
        )
        selected_positions = JobPosition.objects.filter(
            pk__in=[self.position.pk, inactive_position.pk]
        )
        model_admin = JobPositionAdmin(JobPosition, AdminSite())
        model_admin.message_user = Mock()
        request = RequestFactory().post("/admin/commanddesk/jobposition/")

        activate_job_positions(model_admin, request, selected_positions)
        self.position.refresh_from_db()
        inactive_position.refresh_from_db()
        self.assertTrue(self.position.is_active)
        self.assertTrue(inactive_position.is_active)

        deactivate_job_positions(model_admin, request, selected_positions)
        self.position.refresh_from_db()
        inactive_position.refresh_from_db()
        self.assertFalse(self.position.is_active)
        self.assertFalse(inactive_position.is_active)

        self.assertEqual(model_admin.message_user.call_count, 2)
