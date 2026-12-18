import os
import requests
from dotenv import load_dotenv


# Load environment variables
load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


# API endpoints
COMPANY_URL = "https://recherche-entreprises.api.gouv.fr/search"
TELEGRAM_URL = f"https://api.telegram.org/bot{TOKEN}/sendMessage"


# Retrieve and verify company information
def verify_company(company_id):

    params = {"q": company_id}

    response = requests.get(
        COMPANY_URL,
        params=params,
        timeout=15
    )

    response.raise_for_status()
    data = response.json()

    if not data["results"]:
        return None

    company = data["results"][0]

    if company["siren"] != company_id:
        return None

    status = company["etat_administratif"]
    managers = len(company.get("dirigeants") or [])

    if status != "A":
        result = "Manual Review - Company not active"
    elif managers == 0:
        result = "Manual Review - Missing management data"
    else:
        result = "Initial Check Passed"

    return {
        "name": company["nom_complet"],
        "id": company_id,
        "status": status,
        "managers": managers,
        "result": result
    }


# Send report to Telegram
def send_notification(company):

    message = (
        f"Company Verification Report\n\n"
        f"Company: {company['name']}\n"
        f"Registration ID: {company['id']}\n"
        f"Status: {company['status']}\n"
        f"Management records: {company['managers']}\n"
        f"Result: {company['result']}"
    )

    payload = {
        "chat_id": CHAT_ID,
        "text": message
    }

    response = requests.post(
        TELEGRAM_URL,
        json=payload,
        timeout=15
    )

    print("Status Code:", response.status_code)
    print("Description:", response.json().get("description"))
    return response.json()["ok"]


# Main workflow
def main():

    company_id = input("Enter company registration ID: ").strip()

    company = verify_company(company_id)

    if company is None:
        print("Company not found")
        return

    success = send_notification(company)

    if success:
        print("Report sent successfully!")
    else:
        print("Notification failed")


if __name__ == "__main__":
    main()