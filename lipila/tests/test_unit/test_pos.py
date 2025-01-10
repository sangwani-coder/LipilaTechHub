from django.test import TestCase
from lipila.models import Businesse, PosTransaction
from lipila.utils import save_pos_transaction, generate_pdf_receipt
from .base import BaseTestCase

class UtilsTestCase(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        self.business = Businesse.objects.create(name="Test Business", owner=self.user)
        self.items = '{"item1": 2, "item2": 3}'
        self.amount = 100.00
        self.currency = "USD"
        

    def test_save_pos_transaction(self):
        transaction = save_pos_transaction(self.business, self.items, self.amount, self.currency)
        self.assertIsInstance(transaction, PosTransaction)
        self.assertEqual(transaction.business, self.business)
        self.assertEqual(transaction.item, self.items)
        self.assertEqual(transaction.amount, self.amount)
        self.assertEqual(transaction.currency, self.currency)


    def test_generate_pdf_receipt(self):
        transaction = PosTransaction.objects.create(
            business=self.business,
            item=self.items,
            amount=self.amount,
            currency=self.currency
        )
        pdf = generate_pdf_receipt(transaction)
        self.assertIsNotNone(pdf)
        self.assertTrue(pdf.startswith(b'%PDF'))

