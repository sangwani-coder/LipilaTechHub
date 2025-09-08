from django.contrib.messages import get_messages
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.contenttypes.models import ContentType
from commanddesk.models import Document, DocumentItem, Businesse, Customer 
from commanddesk.forms import DocumentItemForm 
from django.contrib.auth import get_user_model
User = get_user_model()


class DocumentViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.business = Businesse.objects.create(owner=self.user, name="Test Business")
        self.customer = Customer.objects.create(
            first_name="Test Customer", last_name="Last", business=self.business)
        self.document = Document.objects.create(
            created_by=self.user,
            customer=self.customer,
        )
        self.document_item = DocumentItem.objects.create(
            content_type=ContentType.objects.get_for_model(self.document),
            object_id=self.document.id,
            name="Test Item",
            description="Test Description",
            quantity=1,
            unit_price=100.00,
        )

    def test_create_sales_doc_get(self):
        """Test the Invoice or quote creation form is displayed correctly."""
        self.client.login(username="testuser", password="testpass")
        response = self.client.get(reverse("create_sales_doc"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commanddesk/create_sales_doc.html")
        self.assertIn("customers", response.context)


    def test_document_create_get(self):
        """Test the document creation form is displayed correctly."""
        self.client.login(username="testuser", password="testpass")
        response = self.client.get(reverse("document_create", args=[self.customer.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commanddesk/document_create.html")
        self.assertIn("formset", response.context)
        self.assertIn("bill_to", response.context)
        self.assertTrue(type(response.context['formset'].forms[0]) == DocumentItemForm)
        self.assertTrue(type(response.context['bill_to']) == Customer)
        self.assertIn("Test Customer", response.context['bill_to'].first_name)

    def test_invoice_document_create_post(self):
        """Test creating a document of type INVOICE with valid data."""
        self.client.login(username="testuser", password="testpass")
        data = {
            "due_date": "2023-12-31",
            "form-TOTAL_FORMS": "1",
            "form-INITIAL_FORMS": "0",
            "form-MIN_NUM_FORMS": "0",
            "form-MAX_NUM_FORMS": "1000",
            "form-0-name": "Item 1",
            "form-0-description": "Description 1",
            "form-0-quantity": "2",
            "form-0-unit_price": "50.00",
        }
        response = self.client.post(reverse("document_create", args=[self.customer.id]), data)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("document_detail", args=[Document.objects.latest("id").id]))

        # Verify the document was created
        document = Document.objects.latest("id")
        self.assertEqual(document.items.count(), 1)
        self.assertEqual(document.document_type, "INVOICE")
        self.assertEqual(document.document_number[:3], "INV")

        # Verify the success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "Invoice created successfully.")

    def test_quote_document_create_post(self):
        """Test creating a document of type QUOTE with valid data."""
        self.client.login(username="testuser", password="testpass")
        data = {
            "due_date": "2023-12-31",
            "form-TOTAL_FORMS": "1",
            "form-INITIAL_FORMS": "0",
            "form-MIN_NUM_FORMS": "0",
            "form-MAX_NUM_FORMS": "1000",
            "form-0-name": "Item 1",
            "form-0-description": "Description 1",
            "form-0-quantity": "2",
            "form-0-unit_price": "50.00",
        }
        # create url with parameter type=quote to url
        url = reverse("document_create", args=[self.customer.id]) + "?type=quote"
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("document_detail", args=[Document.objects.latest("id").id]))

        # Verify the document was created
        document = Document.objects.latest("id")
        self.assertEqual(document.items.count(), 1)
        self.assertEqual(document.document_type, "QUOTE")
        self.assertEqual(document.document_number[:3], "QUO")

        # Verify the success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "Quote created successfully.")

    def test_document_list(self):
        """Test listing documents."""
        self.client.login(username="testuser", password="testpass")
        response = self.client.get(reverse("document_list", args=["invoice"]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commanddesk/document_list.html")
        self.assertIn("documents", response.context)
        self.assertEqual(len(response.context["documents"]), 1)

    def test_document_detail(self):
        """Test viewing document details."""
        self.client.login(username="testuser", password="testpass")
        response = self.client.get(reverse("document_detail", args=[self.document.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commanddesk/document_detail.html")
        self.assertIn("document", response.context)
        self.assertEqual(response.context["document"], self.document)

    def test_document_edit_get(self):
        """Test the document edit form is displayed correctly."""
        self.client.login(username="testuser", password="testpass")
        response = self.client.get(reverse("quickquote:document_edit", args=[self.document.document_number]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commanddesk/document_edit.html")
        self.assertIn("formset", response.context)
        self.assertIn("initial_data", response.context)
        self.assertEqual(self.document.document_type, "INVOICE")

    def test_document_edit_post(self):
        """Test editing a document with valid data."""
        self.client.login(username="testuser", password="testpass")
        data = {
            "due_date": "2023-12-31",
            "tax": "16.00",
            "tax_calc_type": "forward",
            "form-TOTAL_FORMS": "1",
            "form-INITIAL_FORMS": "0",
            "form-MIN_NUM_FORMS": "0",
            "form-MAX_NUM_FORMS": "1000",
            "form-0-name": "Updated Item",
            "form-0-description": "Updated Description",
            "form-0-quantity": "3",
            "form-0-unit_price": "75.00",
        }
        response = self.client.post(reverse("quickquote:document_edit", args=[self.document.document_number]), data)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("document_detail", args=[self.document.id]))

        # Verify the document was updated
        document = Document.objects.get(id=self.document.id)
        self.assertEqual(document.items.count(), 1)

        # Verify the success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "Invoice updated successfully.")