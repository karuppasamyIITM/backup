# -*- coding: utf-8 -*-
"""
Created on Thu Sep 18 13:02:09 2025

@author: karup
"""
import logging  # Logs messages for debugging and monitoring
import sys  # Provides system-specific parameters and functions
import yaml  # Parses and writes YAML configuration files
import requests  # Sends HTTP requests to APIs and web services
import os  # Interacts with the operating system (e.g., environment variables, file handling)
import pandas as pd  # Handles data manipulation and analysis
from google.cloud import bigquery  # Interfaces with Google BigQuery for querying and managing data
import subprocess  # Executes shell commands and processes
import json  # Parses and manipulates JSON data
from datetime import datetime, date  # Handles date and time operations
import numpy as np
import re
#Admission Letter
import hashlib
import qrcode

# Fee receipt processing
import io  # Manages in-memory file-like objects
from reportlab.pdfgen import canvas  # Generates PDF files
from reportlab.lib.pagesizes import letter  # Defines standard letter page size for PDFs
from PyPDF2 import PdfReader, PdfWriter  # Reads and modifies PDF files

from PIL import Image, UnidentifiedImageError

start_time = datetime.now()
# Set up logging
log_file = "execution_log.log"
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s", handlers=[
    logging.FileHandler(log_file),
    logging.StreamHandler(sys.stdout)
])

# INPUT START 
term_code = "F3-2025"
dad_qualifier_term_code = "F3-2025"
programs = ["DS"]
configfile = yaml.safe_load(open('C:/ksams/AllConfig/EntityApi/config.yaml'))
queryfile = yaml.safe_load(open('C:/ksams/AllConfig/Query/query.yaml'))
file_data_path = r"C:/ksams/API/Automation/Qualifier_process/"
APPLICATION_SUMMARY = file_data_path+"APPLICATION_SUMMARY/APPLICATION_SUMMARY.xlsx"
FIRST_TERM = ("F1", 2021)
TERM_PATTERN = re.compile(r"(?P<term>F[1-3])-?(?P<year>\d{4})")
TERM_MAPPING = {
    "F1": "January",
    "F2": "May",
    "F3": "September"
}
# INPUT END


from concurrent.futures import ProcessPoolExecutor, as_completed
                
def convert_np_ints(obj):
    """Recursively converts numpy int64 values to Python int."""
    if isinstance(obj, dict):
        return {k: convert_np_ints(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_np_ints(i) for i in obj]
    elif isinstance(obj, np.integer):
        return int(obj)
    else:
        return obj
def workflow_api_call(program, payload, url, result):
    """Makes an API call to the specified program's endpoint with the given payload."""

    # Convert numpy int64 values to standard int
    payload = convert_np_ints(payload)
    # Define API URL and API Key based on program
    program_config = {
        "DS": {"url": configfile.get("DS_URL", ""), "key": configfile.get("DS_API_KEY", "")},
        "DAD": {"url": configfile.get("DAD_URL", ""), "key": configfile.get("DAD_API_KEY", "")},
        "ES": {"url": configfile.get("ES_URL", ""), "key": configfile.get("ES_API_KEY", "")},
        "WMT": {"url": configfile.get("WMT_URL", ""), "key": configfile.get("WMT_API_KEY", "")},
    }

    if program not in program_config:
        raise ValueError(f"Invalid program: {program}")

    baseurl = program_config[program]["url"] + url
    apikey = program_config[program]["key"]

    if not baseurl or not apikey:
        raise ValueError(f"Missing API URL or Key for program: {program}")

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "x-api-key": apikey
    }

    try:
        response = requests.post(baseurl, json=payload, headers=headers)

        if response.status_code == 500:
            logging.error("Server returned HTTP 500 Internal Server Error. Check API logs.")
        
        if result == "response":
            return response.json()
        else:
            return str(response.status_code)

    except requests.exceptions.RequestException as e:
        logging.error(f"Error during API call: {e}")
        raise

def process_payment(row, configfile):
    try:
        data = json.loads(row['notes'])
    except (json.JSONDecodeError, TypeError):
        return None  # skip invalid JSON

    if row['payment_status'] != "captured" or not all(k in data for k in ('app_name', 'user_account', 'application_number')):
        return None

    app_name = data['app_name']
    if app_name == "online-degree-app":
        program = "DS"
    elif app_name == "diploma-app-327005":
        program = "DAD"
    elif app_name == "es-app-project":
        program = "ES"
    else:
        return None

    account_id = data['user_account']
    application_id = data['application_number']
    email = data.get('email', '')

    payment_id = row['ID']
    comment = "Updated by K via rasorpay sync."
    order_status = "paid"
    payment_status = "captured"

    # Step 1: fetch application details
    url = "/admin-api/application/details"
    payload = {
        "meta": {"timestamp": ""},
        "data": {"account_id": account_id, "application_id": application_id}
    }
    data_res = workflow_api_call(program, payload, url, 'response')

    application_status = data_res['data']['application']['application_status']
    application_type = data_res['data']['application']['application_type']
    previous_application_id = data_res['data']['application']['previous_application_id']

    # Step 2: handle submit or payment done
    if application_status in ("DRAFT", "CLOSE_ABANDONED"):
        if (previous_application_id in (0, None)) and (application_type == "QUALIFIER"):
            print("PAYMENT DONE " + email)
            url = "/admin-api/application/payment-done"
        else:
            print("SUBMIT " + email)
            url = "/admin-api/application/submit"

        payload = {
            "meta": {"timestamp": ""},
            "data": {"account_id": account_id, "application_id": application_id, "force": 1}
        }
        workflow_api_call(program, payload, url, "status_code")

        # Step 3: update payment
        url = "/admin-api/order-payment/update"
        payload = {
            "meta": {"timestamp": ""},
            "data": {
                "account_id": str(account_id),
                "application_id": str(application_id),
                "payment_id": str(payment_id),
                "comment": str(comment),
                "order_status": str(order_status),
                "payment_status": str(payment_status)
            }
        }
        workflow_api_call(program, payload, url, "status_code")

    return f"Processed {email}"


def payment_consolidation(configfile, max_workers=10):
    print(configfile['DS_RASORPAY_SYNC'])
    csv = pd.read_csv(configfile['DS_RASORPAY_SYNC']).drop_duplicates()
    print(f"Total records: {len(csv)}")

    results = []
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_payment, row, configfile): idx for idx, row in csv.iterrows()}
        for future in as_completed(futures):
            try:
                result = future.result()
                if result:
                    results.append(result)
            except Exception as e:
                print(f"Error in row {futures[future]}: {e}")

    print(f"Completed {len(results)} successful updates")
    return results


if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()  # good practice on Windows

    payment_consolidation(configfile)