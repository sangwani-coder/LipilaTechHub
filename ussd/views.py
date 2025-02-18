from django.http import HttpResponse
from CommandDesk.models import Businesse
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def ussd_callback(request):
    session_id = request.POST.get("sessionId", None)
    service_code = request.POST.get("serviceCode", None)
    phone_number = request.POST.get("phoneNumber", None)
    text = request.POST.get("text", "")
    business_data = {}

    response = ""
    text_array = text.split("*")
    # Initial menu
    if text == "":
        response = "CON Welcome to Lipila USSD Service\n"
        response += "1. Make a Payment\n"
        response += "2. Exit"

    # Handle "Make a Payment" option
    elif text == "1":
        response = "CON Enter the payment code:\n"

    # Handle "Exit" option
    elif text == "2":
        response = "END Exiting application."

    # Handle payment code input
    elif len(text_array) == 2 and text_array[0] == "1":
        payment_code = text_array[1]
        try:
            business = Businesse.objects.get(unique_id=payment_code)
            response = f"CON Business found: {business.name}\n"
            response += "1. Proceed to payment\n"
            response += "2. Cancel\n"
            business_data["business_name"] = business.name
            business_data["unique_id"] = business.unique_id
        except Businesse.DoesNotExist:
            response = "END Invalid payment code. Please try again.\n"

    # Handle "Proceed to payment"
    elif len(text_array) == 3 and text_array[0] == "1" and text_array[2] == "1":
        business_name = business_data["business_name"]
        response = f"END Payment to {business_name} is being processed. Thank you.\n"

    # Handle "Cancel"
    elif len(text_array) == 3 and text_array[0] == "1" and text_array[2] == "2":
        response = "END Payment process cancelled. Thank you for using Lipila.\n"

    # Default response for unexpected input
    else:
        response = "END Invalid input. Please try again.\n"

    return HttpResponse(response, content_type="text/plain")
