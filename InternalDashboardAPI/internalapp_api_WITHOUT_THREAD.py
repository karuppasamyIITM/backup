# -*- coding: utf-8 -*-
"""
Created on Sat Apr 26 13:18:09 2025

@author: karup
"""

import pandas as pd
import json
import requests
import uuid

mac = ':'.join(['{:02x}'.format((uuid.getnode() >> ele) & 0xff)
                for ele in range(40, -1, -8)])


apitype = "StudentEmailIDUpdate"#input("Enter The API Type : ")
secretnumber = "20085671922"#input("Enter The OTP. : ")
apikey = "MjU0Nzg4ODk3MzgxODE4Mzg3MDAyMDY="#input("Enter The API Key : ")
csv_url = input("Enter The CSV File Path : ")
csv = pd.read_csv(csv_url.replace('"',''))

url = "https://internalapp.nptel.ac.in/POD/API/AddInternalApi.php"

headers = {
    "Content-Type": "application/json",
    "Cache-Control": "no-cache"
}

# Get all CSV headers
csv_fields = csv.columns.tolist()

for idx, row in csv.iterrows():
    try:
        # Skip the row if all values are empty or NaN
        if row.isnull().all():
            print(f"Row {idx} skipped because it's empty.")
            continue

        payload = {
            "apikey": apikey,
            "secretnumber": secretnumber,
            "apitype": apitype,
            "mac_address": mac,
        }

        for field in csv_fields:
            value = row[field]
            # Optionally skip fields that are empty/null
            if pd.notnull(value):
                payload[field] =  value

        response = requests.post(url, headers=headers, json=payload)
        print(payload)
        print(f"Row {idx}: Status {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Row {idx} failed with error: {e}")