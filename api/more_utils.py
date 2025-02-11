from api.momo import MtnMomo
from django.conf import settings

redis_client = settings.REDIS_CLIENT

def initialize_mtn_sandbox_and_tokens():
    """Provision sandbox and initialize API tokens for MTN."""
    print(f"Initializing MTN sandbox and token.")
    api_key1 = redis_client.get("api_key_collection")
    # api_key2 = redis_client.get("api_key_disbursement")
    x_reference_id = redis_client.get("x_reference_id")
    cache_key_col = redis_client.get("mtn_api_token_collection")
    # cache_key_dis = redis_client.get("mtn_api_token_disbursement")

    endpoints = [
        ("collection", settings.MTN_COLLECTIONS_KEY),
        ("disbursement", settings.MTN_DISBURSEMENT_KEY),
    ]

    # Check if tokens are missing or expired
    if api_key1 is None or cache_key_col is None or x_reference_id is None:
        for endpoint, subscription_key in endpoints:
            try:
                mtn_momo = MtnMomo()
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
    

    
