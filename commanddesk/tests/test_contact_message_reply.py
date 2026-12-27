from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from commanddesk.models import ContactMessage
from commanddesk.serializers import MessageSerializer


class ContactMessageReplyTests(TestCase):
    def setUp(self):
        admin_user = get_user_model().objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="password",
        )
        self.client.force_login(admin_user)
        self.contact_message = ContactMessage.objects.create(
            name="A Customer",
            email="customer@example.com",
            message="I would like more information.",
        )
        self.reply_url = reverse(
            "admin:commanddesk_contactmessage_reply",
            args=[self.contact_message.pk],
        )

    def test_optional_subject_is_available_in_the_message_api(self):
        message = ContactMessage.objects.get(pk=self.contact_message.pk)
        self.assertEqual(message.subject, "")
        self.assertEqual(message.get_reply_subject(), "Re: Your message to Lipila Technologies")

        serializer = MessageSerializer(
            data={
                "name": "Another Customer",
                "email": "another@example.com",
                "subject": "Pricing question",
                "message": "Could you share your pricing?",
            }
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        saved_message = serializer.save()
        self.assertEqual(saved_message.subject, "Pricing question")

    def test_reply_page_shows_message_preview_and_prefills_recipient_and_subject(self):
        self.contact_message.subject = "Product inquiry"
        self.contact_message.save(update_fields=["subject"])

        response = self.client.get(self.reply_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.contact_message.message)
        self.assertEqual(
            response.context["form"]["recipient"].value(),
            "customer@example.com",
        )
        self.assertEqual(
            response.context["form"]["subject"].value(),
            "Product inquiry",
        )

    def test_contact_message_admin_page_links_to_reply_form(self):
        change_url = reverse(
            "admin:commanddesk_contactmessage_change",
            args=[self.contact_message.pk],
        )

        response = self.client.get(change_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.reply_url)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        DEFAULT_FROM_EMAIL="support@lipila.com",
    )
    def test_reply_sends_subject_and_html_email(self):
        response = self.client.post(
            self.reply_url,
            {
                "recipient": "customer@example.com",
                "subject": "Re: Product inquiry",
                "body": "Thanks for reaching out.",
                "action": "send",
            },
        )

        self.assertEqual(response.status_code, 302)
        from django.core import mail

        sent_email = mail.outbox[0]
        self.assertEqual(sent_email.subject, "Re: Product inquiry")
        self.assertEqual(sent_email.to, ["customer@example.com"])
        self.assertEqual(sent_email.from_email, "support@lipila.com")
        self.assertEqual(len(sent_email.alternatives), 1)
        self.assertIn("Thanks for reaching out.", sent_email.alternatives[0][0])

    def test_email_app_option_builds_a_prefilled_mailto_draft(self):
        response = self.client.post(
            self.reply_url,
            {
                "recipient": "customer@example.com",
                "subject": "Re: Product inquiry",
                "body": "Thanks for reaching out.",
                "action": "mailto",
            },
        )

        self.assertEqual(response.status_code, 200)
        mailto_url = response.context["mailto_url"]
        parsed_url = urlsplit(mailto_url)
        parameters = parse_qs(parsed_url.query)

        self.assertEqual(parsed_url.scheme, "mailto")
        self.assertEqual(parsed_url.path, "customer@example.com")
        self.assertEqual(parameters["subject"], ["Re: Product inquiry"])
        self.assertEqual(parameters["body"], ["Thanks for reaching out."])
