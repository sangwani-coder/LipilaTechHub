from api.momo import MtnMomo
from django.conf import settings
from .utils import generate_transaction_id


def initialize_mtn_sandbox_and_tokens():
    """Provision sandbox and initialize API tokens for MTN."""
    endpoints = [
        ("collection", settings.MTN_COLLECTIONS_KEY),
        ("disbursement", settings.MTN_DISBURSEMENT_KEY),
    ]


    for endpoint, subscription_key in endpoints:
        try:
            mtn_momo = MtnMomo(x_reference_id=generate_transaction_id())
            mtn_momo.subscription_key = subscription_key
            mtn_momo.provision_sandbox()
            mtn_momo.get_api_token(endpoint)
            print(f"Successfully initialized MTN {endpoint} sandbox and token.")
        except Exception as e:
            print(f"Failed to initialize MTN {endpoint} sandbox and token: {str(e)}")

