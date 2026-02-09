# -*- coding: utf-8 -*-
"""
Created on Mon Dec 29 14:41:38 2025

@author: karup
"""

# -*- coding: utf-8 -*-
"""
Created on Mon Dec 29 12:18:34 2025

@author: karup
"""

import requests
import pandas as pd
import yaml
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed

# -----------------------------
# LOAD CONFIG
# -----------------------------
configfile = yaml.safe_load(
    open('C:/ksams/AllConfig/EntityApi/config.yaml', encoding="utf-8")
)

# -----------------------------
# NUMPY → PYTHON CONVERTER
# -----------------------------
def convert_numpy(obj):
    if isinstance(obj, dict):
        return {k: convert_numpy(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy(i) for i in obj]
    elif isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        return float(obj)
    return obj

# -----------------------------
# GET BASE URL + API KEY
# -----------------------------
def get_program_config(program):
    mapping = {
        "DS": ("DS_URL", "DS_API_KEY"),
        "DAD": ("DAD_URL", "DAD_API_KEY"),
        "ES": ("ES_URL", "ES_API_KEY"),
        "WMT": ("WMT_URL", "WMT_API_KEY")
    }

    if program not in mapping:
        return None, None

    url_key, api_key = mapping[program]
    return configfile[url_key], configfile[api_key]

# -----------------------------
# GET ACCOUNT ID
# -----------------------------
def get_account(email, program):
    base, apikey = get_program_config(program)
    if not base:
        return None

    payload = {
        "meta": {"timestamp": ""},
        "data": {
            "type": "email",
            "find": email
        }
    }

    headers = {
        "Content-Type": "application/json",
        "x-api-key": apikey
    }

    try:
        response = requests.post(
            base + "/admin-api/account-details/get",
            json=payload,
            headers=headers,
            timeout=15
        )
        r = response.json()
        return r.get("data", {}).get("id")
    except Exception:
        return None

# -----------------------------
# PROCESS SINGLE ROW
# -----------------------------
def process_row(i, row):
    program = row["program"]
    email = row["email"]

    base, apikey = get_program_config(program)
    if not base:
        return i, "Failed", "Invalid program"

    account_id = get_account(email, program)
    if not account_id:
        return i, "Failed", "Account not found"

    payload = {
        "meta": {"timestamp": ""},
        "data": {
            "account_id": str(account_id),
            "program_type": "IITM_BS_DSA",
            "level":"FOUNDATION"
        }
    }
    print(payload)
    payload = convert_numpy(payload)

    headers = {
        "Content-Type": "application/json",
        "x-api-key": apikey
    }

    try:
        response = requests.post(
            base + "/admin-api/student-credits/refresh",
            json=payload,
            headers=headers,
            timeout=20
        )

        r = response.json()

        if response.status_code == 200:
            return i, "Success", r.get("message", "Student credits reset")
        else:
            return i, f"Failed ({response.status_code})", r.get("error", {}).get("message", "API error")

    except Exception as e:
        return i, "Failed", str(e)

# -----------------------------
# MAIN
# -----------------------------
input_file_path = "C:/Users/karup/Downloads/bquxjob_3fbf1dc6_19b68e1a59d - Copy.csv"
df = pd.read_csv(input_file_path, encoding="utf-8")

TOTAL = len(df)
completed = 0

MAX_WORKERS = 8  # Safe for production APIs

print(f"Starting parallel processing for {TOTAL} records...\n")

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = [
        executor.submit(process_row, i, row)
        for i, row in df.iterrows()
    ]

    for future in as_completed(futures):
        i, status, message = future.result()
        df.at[i, "status"] = status
        df.at[i, "message"] = message

        completed += 1
        if completed % 10 == 0 or completed == TOTAL:
            print(f"Processed {completed}/{TOTAL}")

# -----------------------------
# SAVE OUTPUT
# -----------------------------
df.to_csv(input_file_path, index=False)
print("\nParallel processing completed successfully.")
