import pandas as pd
import json
import requests
import uuid

mac = ':'.join(['{:02x}'.format((uuid.getnode() >> ele) & 0xff)
                for ele in range(40, -1, -8)])


apitype = "PaymentConsolidation"
secretnumber =  input("Enter The OTP. : ")
apikey = "NDc3ODc2MjIwNTU2MzE3NDQ2ODI1NzU="#input("Enter The API Key : ")
csv_url = input("Enter The CSV File Path : ")


url = "https://internalapp.nptel.ac.in/POD/API/AddInternalApi.php"

csv = pd.read_csv(csv_url.replace('"',''))

for x in range(len(csv)):
    print(len(csv))
    try:
        data = json.loads(csv.loc[x, 'notes'])
        app_name = data.get('app_name')

        if app_name == "online-degree-app":
            program = "DS"
        elif app_name == "diploma-app-327005":
            program = "DAD"
        elif app_name == "es-app-project":
            program = "ES"
        else:
            continue

        account_id = data.get('user_account')
        application_id = data.get('application_number')
        email = data.get('email')
        payment_id = csv.loc[x, 'id']
        comment = "Updated by Accounts Team via rasorpay sync."
        order_status = "paid"
        payment_status = "captured"
        status = csv.loc[x, 'status']

        if status == "captured":
            payload = {
                "program": program,
                "apikey": apikey,
                "secretnumber": secretnumber,
                "mac_address": mac,
                "apitype": "PaymentConsolidation",
                "email": email,
                "account_id": account_id,
                "application_id": application_id,
                "payment_id": payment_id,
                "order_status": order_status,
                "payment_status": payment_status,
                "comment": comment
            }

            headers = {
                "Content-Type": "application/json",
                "Cache-Control": "no-cache"
            }

            response = requests.post(url, headers=headers, json=payload)
            print(payload)

    except (KeyError, json.JSONDecodeError):
        pass