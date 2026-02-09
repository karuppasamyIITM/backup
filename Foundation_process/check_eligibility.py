# -*- coding: utf-8 -*-
"""
Created on Wed Apr 23 18:23:24 2025

@author: karup
"""
import yaml
import json
import logging
from datetime import datetime
import requests
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm   # progress bar
import os

# --------------------------------------------------------
# Logging setup
# --------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# --------------------------------------------------------
# Load config
# --------------------------------------------------------
configfile = yaml.safe_load(open('C:\ksams\AllConfig\EntityApi/config.yaml'))
apikey = configfile['DS_API_KEY']
url = configfile['DS_URL'] + "/admin-api/course-registration/eligibility"

headers = {
    "Content-Type": "application/json",
    "x-api-key": apikey
}

# --------------------------------------------------------
# Load input CSV
# --------------------------------------------------------
input_file_path = input("Enter the Csv file name and ext : ").strip()

# Handle file:// style input (e.g. file:///C:/Users/karup/Downloads/file.csv)
if input_file_path.lower().startswith("file://"):
    input_file_path = input_file_path.replace("file:///", "").replace("file://", "")
    input_file_path = input_file_path.replace("/", "\\")

# Normalize absolute path
input_file_path = os.path.abspath(input_file_path)

csv = pd.read_csv(input_file_path, encoding="utf-8")

# Ensure output columns exist
output_cols = [
    "status", "message", "roll_number", "current_level",
    "student_type", "course_registration_type", "eligible", "reason"
]
for col in output_cols:
    if col not in csv.columns:
        csv[col] = ""

# --------------------------------------------------------
# Process one row
# --------------------------------------------------------
def process_row(i):
    try:
        account_id = str(csv.at[i, "account_id"])[:-1]
        payload = {
            "meta": {"timestamp": datetime.now().isoformat()},
            "data": {
                "account_id": account_id,
                "ignore_validations": [
                    "FormOpenedValidationHandler",
                    "BetaTesterValidationHandler"
                ]
            }
        }

        response = requests.post(url, json=payload, headers=headers, timeout=30)

        try:
            r = response.json()
        except ValueError:
            r = {"error": {"message": response.text}}

        row = {
            "status": "Success" if response.status_code == 200 else f"Failed: {response.status_code}",
            "message": r.get("error", {}).get("message", "No error message found"),
        }

        data = r.get("data", {})
        row.update({
            "roll_number": data.get("roll_number"),
            "current_level": data.get("current_level"),
            "student_type": data.get("student_type"),
            "course_registration_type": data.get("course_registration_type"),
            "eligible": data.get("eligible"),
            "reason": data.get("reason"),
        })

        return i, row

    except Exception as e:
        return i, {
            "status": "Failed: Exception",
            "message": str(e)
        }

# --------------------------------------------------------
# Run in parallel with progress bar
# --------------------------------------------------------
with ThreadPoolExecutor(max_workers=20) as executor:
    futures = [executor.submit(process_row, i) for i in csv.index]
    for future in tqdm(as_completed(futures), total=len(futures), desc="Processing"):
        i, result = future.result()
        for key, value in result.items():
            csv.at[i, key] = value

# --------------------------------------------------------
# Save output to new CSV
# --------------------------------------------------------
base, ext = os.path.splitext(input_file_path)
output_file_path = f"{base}_output{ext}"

# Ensure folder exists
os.makedirs(os.path.dirname(output_file_path), exist_ok=True)

csv.to_csv(output_file_path, index=False, encoding="utf-8-sig")
logging.info(f"✅ Finished. Results saved to {output_file_path}")
