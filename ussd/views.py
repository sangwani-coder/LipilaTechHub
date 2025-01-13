from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def ussd_callback(request):
    # Parse incoming USSD request
    session_id = request.POST.get("sessionId", None)
    service_code = request.POST.get("serviceCode", None)
    phone_number = request.POST.get("phoneNumber", None)
    text = request.POST.get("text", "")

    # Initialize response
    response = ""

    # USSD Logic
    if text == "":
        response = "CON What would you want to check? \n"
        response += "1. My Account \n"
        response += "2. My phone number"

    elif text == "1":
        response = "CON Choose account information you want to view \n"
        response += "1. Account number \n"
        response += "2. Account balance"

    elif text == "1*1":
        account_number = "ACC1001"
        response = f"END Your account number is {account_number}"

    elif text == "1*2":
        balance = "ZMW 10,000"
        response = f"END Your balance is {balance}"

    elif text == "2":
        response = f"END This is your phone number {phone_number}"

    else:
        response = "END Invalid input. Try again."

    return HttpResponse(response, content_type="text/plain")
