import re
from extract_company import extract_company
from main import verify_company, send_notification


def main():
    message = input("Customer message: ")

    data = extract_company(message)
    siren = data["siren"]

    candidates = set(re.findall(r"(?<!\d)[0-9]{9}(?!\d)", message))

    if not siren or not data["company_name"]:
        print("Manual Review: Missing or ambiguous data")
        return

    if len(candidates) != 1 or siren not in candidates:
        print("Manual Review: Uncertain registration ID")
        return

    if input("Query official registry? (y/n): ").lower() != "y":
        return

    company = verify_company(siren)

    if company is None:
        print("Manual Review: Company not found")
        return

    if company["name"].strip().casefold() != data["company_name"].strip().casefold():
        print("Manual Review: Company name mismatch")
        return

    print(company)

    if input("Send Telegram report? (y/n): ").lower() == "y":
        send_notification(company)


if __name__ == "__main__":
    main()
