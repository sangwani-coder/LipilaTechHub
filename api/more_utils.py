from api.momo import MtnMomo
from django.conf import settings
from .utils import generate_transaction_id

cache = settings.REDIS_CACHE

def initialize_mtn_sandbox_and_tokens():
    """Provision sandbox and initialize API tokens for MTN."""
    print(f"Initializing MTN sandbox and token.")
    api_key1 = cache.get("api_key_collection")
    api_key2 = cache.get("api_key_disbursement")
    x_reference_id = cache.get("x_reference_id")
    cache_key_col = cache.get("mtn_api_token_collection")
    cache_key_dis = cache.get("mtn_api_token_disbursement")

    endpoints = [
        ("collection", settings.MTN_COLLECTIONS_KEY),
        ("disbursement", settings.MTN_DISBURSEMENT_KEY),
    ]

    # Check if tokens are missing or expired
    if not api_key1 and cache_key_col and x_reference_id:
        for endpoint, subscription_key in endpoints:
            try:
                mtn_momo = MtnMomo(x_reference_id=generate_transaction_id())
                mtn_momo.subscription_key = subscription_key
                mtn_momo.provision_sandbox(endpoint)
                mtn_momo.get_api_token(endpoint)
                print(
                    f"Successfully initialized MTN {endpoint} sandbox and token.")
            except Exception as e:
                print(f"Failed to initialize MTN {endpoint} sandbox and token: {str(e)}")
        return "Successfully initialized mtn sandbox"
    else:
        return "Tokens still valid"
    

    
