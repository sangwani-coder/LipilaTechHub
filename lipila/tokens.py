from django.contrib.auth.tokens import PasswordResetTokenGenerator
import six

class BusinessActivationTokenGenerator(PasswordResetTokenGenerator):
    def _make_hash_value(self, business, timestamp):
        return (
            six.text_type(business.pk) + six.text_type(timestamp) +
            six.text_type(business.is_active)
        )

business_activation_token = BusinessActivationTokenGenerator()