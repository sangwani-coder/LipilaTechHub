from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from commanddesk.models import JobPosition


class JobPositionListAPITests(TestCase):
    def setUp(self):
        self.active_position = self.create_position("Active position")
        self.inactive_position = self.create_position(
            "Inactive position", is_active=False
        )
        self.url = reverse("job-list")

    def create_position(self, title, is_active=True):
        return JobPosition.objects.create(
            title=title,
            department="Engineering",
            location="Kitwe",
            job_type="Full-time",
            commitment="Permanent",
            start_date="Immediately",
            compensation="Competitive",
            is_active=is_active,
        )

    def test_public_list_only_returns_active_positions(self):
        response = APIClient().get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [position["id"] for position in response.data],
            [self.active_position.pk],
        )

    def test_authenticated_list_is_active_only_and_inactive_detail_remains_available(self):
        client = APIClient()
        client.force_authenticate(
            user=get_user_model().objects.create_user(
                username="jobs-dashboard", password="password"
            )
        )

        response = client.get(self.url)
        detail_response = client.get(
            reverse("job-detail", args=[self.inactive_position.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [position["id"] for position in response.data],
            [self.active_position.pk],
        )
        self.assertEqual(detail_response.status_code, 200)
