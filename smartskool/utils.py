from .models import SchoolTeacherSponsor

import requests
import json


def send_payment_request_to_api(amount, reference, payment_details):
    url = payment_details['url']
    payload = json.dumps({
        "payer": payment_details['payer_msisdn'],
        "amount": amount,
        "user_reference_id": payment_details['payment_id'],
        "wallet_type": payment_details['wallet_type']
    })
    headers = {
        'Content-Type': 'application/json'
    }

    try:
        response = requests.request("POST", url, headers=headers, data=payload)
        response_data = response.json()
        if response.status_code == 201:
            return {
                "success": True,
                "reference": response_data.get("transaction_id"),
            }
        return {"success": False, "error": response_data.get("message")}
    except requests.RequestException as e:
        return {"success": False, "error": str(e)}


def get_all_sponsors(self, school):
    sponsors = SchoolTeacherSponsor.objects.filter(school=school, role="sponsor")
    return sponsors


def get_student_sponsored(self, sponsor):
    sponsored_students = SchoolTeacherSponsor.objects.get(
        user=sponsor, role="sponsor").sponsored_students.all()
    return sponsored_students
