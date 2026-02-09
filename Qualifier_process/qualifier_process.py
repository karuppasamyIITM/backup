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

from concurrent.futures import ThreadPoolExecutor, as_completed


import concurrent.futures
from tqdm import tqdm  # optional: for nice progress bars
start_time = datetime.now()
# Set up logging
log_file = "execution_log.log"
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s", handlers=[
    logging.FileHandler(log_file),
    logging.StreamHandler(sys.stdout)
])

# INPUT START 
term_code = "F3-2025"
dad_qualifier_term_code = "F1-2026"
programs = ["DAD","DS","ES"]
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

#SUB FUNCTION START
# Function to initialize BigQuery Client
def init_bigquery_client(program):
    key_path = f'C:/ksams/AllConfig/Bigquery/{program}_BIGQUERY.json'
    if not os.path.exists(key_path):
        sys.exit(1)
    return bigquery.Client.from_service_account_json(key_path)

def get_id_hash(account_id,student_document_type,student_docs_hash_key_secret):
    key = str(account_id) + str(student_document_type) + str(student_docs_hash_key_secret)
    m = hashlib.md5()
    m.update(key.encode("utf-8"))
    return m.hexdigest()
  
def get_term_order_code(value):
    if value == "N/A":
        return value
    first_quarter, first_year = FIRST_TERM
    if isinstance(value, int):  # Convert term_order -> term_code
        return f"F{(value - 1) % 3 + 1}-{first_year + (value - 1) // 3}"
    if isinstance(value, str):
        try:
            quarter, year = re.match(TERM_PATTERN, value).groups()
        except AttributeError:
            return "N/A"
        return (int(year) - first_year) * 3 + int(quarter[1])


def term_code_to_readable(term_code):
    prefix, year = term_code.split("-")
    return f"{TERM_MAPPING.get(prefix, prefix)} {year}"
# Function to query BigQuery
def query_bigquery(client, query):
    try:
        # print(query)
        query_job = client.query(query)  # Execute query
        results = query_job.result()  # Fetch results
        # Convert to DataFrame only if results are not empty
        data = pd.DataFrame([dict(row) for row in results]) if results.total_rows > 0 else pd.DataFrame()
        return data
    except Exception as e:
        print(query)  # Replace with logging if needed
        return pd.DataFrame()  # Return empty DataFrame in case of failure

def file_copy_to_cloud(source_path, destination_path):
    command = ["gsutil", "cp", source_path, destination_path]
    try:
        # logging.info(f"Copying files from {source_path} to {destination_path}...")
        subprocess.run(command, check=True, shell=True)
        # logging.info("Files copied successfully!")
    except subprocess.CalledProcessError as e:
        logging.error(f"Error occurred while copying files: {e}")


def file_move_to_cloud(source_path, destination_path):
    command = ["gsutil", "mv", source_path, destination_path]
    try:
        logging.info(f"Copying files from {source_path} to {destination_path}...")
        subprocess.run(command, check=True, shell=True)
        logging.info("Files copied successfully!")
    except subprocess.CalledProcessError as e:
        logging.error(f"Error occurred while copying files: {e}")
                
                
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

#SUB FUNCTION END

#LOGIC FUNCTION START
def payment_consolidation(configfile):
    print(configfile['DS_RASORPAY_SYNC'])
    csv = pd.read_csv(configfile['DS_RASORPAY_SYNC'])
    csv = csv.drop_duplicates()

    print(len(csv))
    i=0
    for x in range(len(csv)):
        i=i+1
        # print(i)
        # print(csv.loc[x,'ID'])
        payment_id=csv.loc[x,'ID']
        # data  = json.loads(csv.loc[x,'notes'])
        
        try:
            data = json.loads(csv.loc[x,'notes'])
        except json.JSONDecodeError:
            continue
        
        
        
        if csv.loc[x, 'payment_status'] == "captured" and all(k in data for k in ('app_name', 'user_account', 'application_number')):
            app_name = data['app_name']
            if app_name=="online-degree-app":
                program="DS"
            elif app_name=="diploma-app-327005":
                program="DAD"
            elif app_name=="es-app-project":
                program="ES"
                
            account_id = data['user_account']
            application_id = data['application_number']
            email = data['email']

            payment_id=payment_id    
            comment="Updated by K via rasorpay sync."
            order_status="paid"
            payment_status="captured"
            url="/admin-api/application/details"  
            payload ={	"meta": {
                    "timestamp": ""
                },
                "data": {
                        "account_id": account_id,  
                        "application_id": application_id 
                }
            }
            
            data = workflow_api_call(program, payload, url,'response')                
                
            application_status = data['data']['application']['application_status'] 
            application_type=data['data']['application']['application_type']
            previous_application_id = data['data']['application']['previous_application_id']
            if application_status=="DRAFT" or  application_status=="CLOSE_ABANDONED" :
                if (previous_application_id == 0 or previous_application_id is None) and (application_type in  ("QUALIFIER")):
                    print("PAYMENT DONE "  +  email)
                    url="/admin-api/application/payment-done"
                else: 
                    print("SUBMIT "  +  email)
                    url="/admin-api/application/submit"
            
                payload ={	"meta": {
                        "timestamp": ""
                    },
                    "data": {
                            "account_id": account_id,  
                            "application_id": application_id,
                        "force": 1
                    }
                }
                res = workflow_api_call(program,payload,url,"status_code")
                # print(res)
                # PAYMENT CAPUTURED
                url="/admin-api/order-payment/update"
                payload = {
                    "meta": {
                        "timestamp": ""
                    },
                    "data": {
                        "account_id": str(account_id),
                        "application_id": str(application_id),
                        "payment_id": str(payment_id),
                        "comment": str(comment),
                        "order_status": str(order_status),
                        "payment_status": str(payment_status)
                    }
                }
                res1=workflow_api_call(program,payload,url,"status_code")
                # print(res1)



def forceful_submision(queryfile, program, db, term_code, client, max_workers=10):
    query = str(queryfile['QUALIFIER_PROCESS']['FORCEFUL_SUBMISSION_QUERY']).format(
        term_code=term_code, db=db
    )
    forceful_submission_results = query_bigquery(client, query)
    url = "/admin-api/application/submit"

    def process_row(row):
        try:
            payload = {
                "meta": {"timestamp": ""},
                "data": {
                    "account_id": row["account_id"],
                    "application_id": row["application_id"],
                    "force": 1
                }
            }
            response = workflow_api_call(program, payload, url, "status_code")
            return {"email": row["email"], "status": response}
        except Exception as e:
            return {"email": row.get("email", "UNKNOWN"), "error": str(e)}

    futures = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for _, row in forceful_submission_results.iterrows():
            futures.append(executor.submit(process_row, row))

        for future in as_completed(futures):
            result = future.result()
            print(result)

    print(f"✅ Completed forceful submission for {len(forceful_submission_results)} students.")

        
def reapply_submitted(queryfile, program, db, term_code, client, max_workers=10):
    query = str(queryfile['QUALIFIER_PROCESS']['REAPPLY_SUBMISSION_QUERY']).format(
        term_code=term_code, db=db
    )
    forceful_submission_results = query_bigquery(client, query)
    url = "/admin-api/application/submit"

    def process_row(row):
        try:
            payload = {
                "meta": {"timestamp": ""},
                "data": {
                    "account_id": row["account_id"],
                    "application_id": row["application_id"],
                    "force": 1
                }
            }
            response = workflow_api_call(program, payload, url, "status_code")
            return {"email": row["email"], "status": response}
        except Exception as e:
            return {"email": row["email"], "error": str(e)}

    futures = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for _, row in forceful_submission_results.iterrows():
            futures.append(executor.submit(process_row, row))

        for future in as_completed(futures):
            result = future.result()
            print(result)

    print(f"✅ Completed reapply submission for {len(forceful_submission_results)} students.")


def forceful_provisional_approved(queryfile, program, db, client, max_workers=10):
    query = queryfile['QUALIFIER_PROCESS']['FORCEFUL_PROVISIONAL_APPROVED_QUERY'].format(db=db)
    results = query_bigquery(client, query)

    def process_row(row):
        try:
            payload = {
                "meta": {"timestamp": ""},
                "data": {
                    "account_id": row["account_id"],
                    "application_id": row["application_id"],
                    "force": 1
                }
            }

            # Step 1: Submit if DRAFT_CORRECTION
            if row["account_id"] == "DRAFT_CORRECTION":
                workflow_api_call(program, payload, "/admin-api/application/submit", "status_code")

            # Step 2: Forceful Provisional Approve
            response = workflow_api_call(program, payload, "/admin-api/application/provisional-approve", "status_code")

            return {"application_id": row["application_id"], "status": response}

        except Exception as e:
            return {"application_id": row.get("application_id"), "error": str(e)}

    futures = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for _, row in results.iterrows():
            futures.append(executor.submit(process_row, row))

        for future in as_completed(futures):
            result = future.result()
            print(result)

    print(f"✅ Completed forceful provisional approval for {len(results)} applications.")
  

def close_abandoned_sc_remove(queryfile, program, db, term_code, client, max_workers=10):
    query = str(queryfile['QUALIFIER_PROCESS']['CLOSE_ABANDONED_STUDENT_COURSE']).format(
        term_code=term_code, db=db
    )
    forceful_submission_results = query_bigquery(client, query)

    url = "/admin-api/student-course/update/status"

    def process_row(row):
        try:
            payload = {
                "meta": {"timestamp": ""},
                "data": {
                    "student_course_id": row["student_course_id"],
                    "comment": "Application status - Close abandoned updated by K.",
                    "active": False
                }
            }
            return workflow_api_call(program, payload, url, "status_code")
        except Exception as e:
            return {"student_course_id": row["student_course_id"], "error": str(e)}

    futures = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for _, row in forceful_submission_results.iterrows():
            futures.append(executor.submit(process_row, row))

        for future in as_completed(futures):
            result = future.result()
            print(result)

    print(f"✅ Completed processing {len(forceful_submission_results)} abandoned student courses.")     
 


# def student_profile_photo_sync(queryfile, program, db, client, table_name, destination_path):
#     query = str(queryfile['QUALIFIER_PROCESS']['STUDENT_PROFILE_PHOTO_SYNC_QUERY']).format(
#         db=db, program=program, table_name=table_name
#     )
#     results = query_bigquery(client, query)
#     for _, row in results.iterrows():
#         print(row['email'])
#         url = "/admin-api/account-details/update"
#         payload = {
#             "meta": {"timestamp": ""},
#             "data": {
#                 "account_id": row['account_id'],  
#                 "official_picture": f"STUDENT_PROFILES/{row['file_name']}"
#             }
#         }
#         workflow_api_call(program, payload, url, "status_code")
#         file_copy_to_cloud(
#             destination_path + row['document_url'],
#             destination_path + f"STUDENT_PROFILES/{row['file_name']}"
#         )
        


def process_student_row(row, program, destination_path):
    """Handles one student's profile photo sync."""
    try:
        # print(f"Processing: {row['email']}")

        # Prepare payload
        payload = {
            "meta": {"timestamp": ""},
            "data": {
                "account_id": row['account_id'],
                "official_picture": f"STUDENT_PROFILES/{row['file_name']}"
            }
        }

        # API call to update student profile
        workflow_api_call(program, payload, "/admin-api/account-details/update", "status_code")

        # Copy file to cloud
        file_copy_to_cloud(
            destination_path + row['document_url'],
            destination_path + f"STUDENT_PROFILES/{row['file_name']}"
        )

    except Exception as e:
        print(f"⚠️ Error processing {row['email']}: {e}")


def student_profile_photo_sync(queryfile, program, db, client, table_name, destination_path, max_workers=10):
    """Syncs student profile photos concurrently using ThreadPoolExecutor."""
    query = str(queryfile['QUALIFIER_PROCESS']['STUDENT_PROFILE_PHOTO_SYNC_QUERY']).format(
        db=db, program=program, table_name=table_name
    )
    results = query_bigquery(client, query)
    print(f"Fetched {len(results)} records to process...")

    # Run with thread pool
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        list(tqdm(
            executor.map(
                lambda row: process_student_row(row, program, destination_path),
                [row for _, row in results.iterrows()]
            ),
            total=len(results),
            desc="Syncing profile photos"
        ))

    print("✅ All profile photos processed successfully.")


def qf_student_current_level_sync(program, client, db, queryfile, table_name, max_workers=10):
    query = str(queryfile['QUALIFIER_PROCESS']['QF_STUDENT_CURRENT_LEVEL_SYNC_QUERY']).format(
        db=db, program=program, table_name=table_name
    )
    results = query_bigquery(client, query)

    url = "/admin-api/account-details/update"

    def process_row(row):
        try:
            payload = {
                "meta": {"timestamp": ""},
                "data": {
                    "account_id": row["account_id"],
                    "current_level": "FOUNDATION"
                }
            }
            return workflow_api_call(program, payload, url, "status_code")
        except Exception as e:
            return {"email": row["email"], "error": str(e)}

    futures = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for _, row in results.iterrows():
            futures.append(executor.submit(process_row, row))

        for future in as_completed(futures):
            result = future.result()
            print(result)

    print(f"✅ Completed processing {len(results)} students.")    
    
    
def qualifier_student_current_level_sync(program, client, db, queryfile, table_name, max_workers=10):
    query = str(queryfile['QUALIFIER_PROCESS']['QUALIFIER_STUDENT_CURRENT_LEVEL_SYNC_QUERY']).format(
        db=db, program=program, table_name=table_name
    )
    results = query_bigquery(client, query)
    url = "/admin-api/account-details/update"

    def process_row(row):
        try:
            payload = {
                "meta": {"timestamp": ""},
                "data": {
                    "account_id": row["account_id"],
                    "current_level": "QUALIFIER"
                }
            }
            response = workflow_api_call(program, payload, url, "status_code")
            return {"email": row["email"], "status": response}
        except Exception as e:
            return {"email": row.get("email", "UNKNOWN"), "error": str(e)}

    futures = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for _, row in results.iterrows():
            futures.append(executor.submit(process_row, row))

        for future in as_completed(futures):
            result = future.result()
            print(result)

    print(f"✅ Completed current level sync for {len(results)} qualifier students.")
        
    
    
def qualifier_student_status_sync(program, client, db, queryfile, table_name, max_workers=10):
    query = str(queryfile['QUALIFIER_PROCESS']['QUALIFIER_STUDENT_STATUS_SYNC_QUERY']).format(
        db=db, program=program, table_name=table_name
    )
    results = query_bigquery(client, query)

    url = "/admin-api/account-details/update/status"

    def process_row(row):
        payload = {
            "meta": {"timestamp": ""},
            "data": {
                "account_id": row['account_id'],
                "student_status": "QUALIFIER_STUDENT"
            }
        }
        return workflow_api_call(program, payload, url, "status_code")

    futures = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for _, row in results.iterrows():
            print(row['email'])
            futures.append(executor.submit(process_row, row))

        for future in as_completed(futures):
            try:
                resp = future.result()
                print("API response:", resp)
            except Exception as e:
                print("Error:", e)

       
def fee_receipt_generation(queryfile,program,db,term_code,client,table_name,destination_path,template,file_data_path):
    
    query = str(queryfile['QUALIFIER_PROCESS']['FEE_RECEIPT_QUERY']).format(term_code=term_code,db=db,table_name=table_name)
    results = query_bigquery(client, query)
    for index, row in results.iterrows():
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=letter)
        application_id=str(row['application_id'])
        can.setFont('Helvetica', 6)
        can.drawString(95, 277, application_id)
        can.drawString(95, 291, date.today().strftime("%d-%b-%Y"))
        can.drawString(95, 264, str(row['full_name']))
        can.drawString(95, 252, str(row['EmailID']))
        can.drawString(95, 237, term_code)
        can.drawString(257, 180, str(row['amount']))
        can.drawString(120, 225, "4")
        can.save()

        packet.seek(0)
        new_pdf = PdfReader(packet)
        existing_pdf = PdfReader(open(template, "rb"))
        output = PdfWriter()
        page = existing_pdf.pages[0]
        page.merge_page(new_pdf.pages[0])
        output.add_page(page)

        output_filepath = os.path.join(file_data_path, "RECEIPT", f"{application_id}.pdf")
        with open(output_filepath, "wb") as outputStream:
            output.write(outputStream)
            
    source_path = os.path.join(file_data_path, "RECEIPT", "*")
    destination_path = destination_path+"FEE_RECEIPT/"+term_code+"/"
    file_move_to_cloud(source_path, destination_path)
    
    for index, row in results.iterrows():
        url="/admin-api/student-document/create"   
        payload = {
            "meta": {"timestamp": ""},
            "data": {
                "account_id": row['account_id'],
                "term_code": term_code,
                "student_document_type": "RECEIPT",
                "student_document_name": term_code + " FEE RECEIPT (" +row['application_type'] + ")",
                "student_document_file_name": "FEE_RECEIPT/"+term_code+"/"+str(row['application_id'])+".pdf",
                "student_document_date": (date.today().strftime("%Y-%m-%d")),
                "student_document_hosting_type": "GOOGLE_CLOUD_STORAGE" 
            }
        } 
        print(payload)
        workflow_api_call(program,payload,url,"status_code")
              

     
def admission_letter_generation(queryfile, program, db, term_code, client, table_name, destination_path, file_data_path, signedurl_path, qr_path):
    # Query for profile
    query = str(queryfile['QUALIFIER_PROCESS']['ADMISSION_LETTER_PROFILE_QUERY']).format(
        term_code=term_code, db=db, table_name=table_name
    )
    profile_results = query_bigquery(client, query)

    if not profile_results.empty:
        profile_results = profile_results.groupby('email').apply(lambda x: x.iloc[0].to_dict()).to_dict()
    else:
        profile_results = {}

    # Query for admission letter data
    query = str(queryfile['QUALIFIER_PROCESS']['ADMISSION_LETTER_QUERY']).format(
        term_code=term_code, db=db, table_name=table_name
    )
    results = query_bigquery(client, query)

    student_docs_hash_key_secret = "8462gfgf73t87365geytfuy8736"
    student_document_type = "ADMISSION_LETTER"

    for index, row in results.iterrows():
        account_id = row['account_id']
        email = row['email']
        qualifier = row['QUALIFIER']
        qualified_year = int(term_code.split("-")[1])

        # Determine valid_term
        if qualifier == 101:
            valid_term = 0
        elif row['QUALIFIER_ELIGIBLE_WEEK'] == 3:
            valid_term = 1
        elif row['QUALIFIER_ELIGIBLE_WEEK'] < 3 and row['QUALIFIER2'] is None:
            valid_term = 0
        else:
            valid_term = 1

        profile = profile_results.get(email, {})
        name = profile.get('Name', 'Default Name')
        year_12th_pass = profile.get('YearOfPassing', qualified_year)

        # Choose input template and term code
        if qualifier == 101:
            IN_FILEPATH = f"INPUT/{program}_JEE_ADMISSION_LETTER.pdf"
            inner_code = int(get_term_order_code(term_code))
        else:
            if year_12th_pass - qualified_year == 0:
                inner_code = int(get_term_order_code(f"F2-{year_12th_pass}"))
                IN_FILEPATH = f"INPUT/{program}_REGULAR_ADMISSION_LETTER.pdf"
            elif year_12th_pass - qualified_year == 1:
                inner_code = int(get_term_order_code(f"F2-{year_12th_pass}"))
                IN_FILEPATH = f"INPUT/{program}_11_ADMISSION_LETTER.pdf"
            else:
                inner_code = int(get_term_order_code(term_code))
                IN_FILEPATH = f"INPUT/{program}_REGULAR_ADMISSION_LETTER.pdf"

        term1 = get_term_order_code(inner_code)
        term2 = get_term_order_code(inner_code + 1)
        term3 = get_term_order_code(inner_code + 2)
        terms = [
            term_code_to_readable(term1),
            term_code_to_readable(term2),
            term_code_to_readable(term3)
        ]

        if len(terms) > 2:
            valid_term = ", ".join(terms[:-1]) + f" and {terms[-1]}"
        elif len(terms) == 2:
            valid_term = " and ".join(terms)
        else:
            valid_term = terms[0]

        student_id_hash = get_id_hash(account_id, student_document_type, student_docs_hash_key_secret)
        
        student_id_url = qr_path + f"document_verification/{student_id_hash}"

        # Generate QR Code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=6,
            border=2,
        )
        qr.add_data(student_id_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        qr_output_dir = os.path.join(file_data_path, "qr")
        os.makedirs(qr_output_dir, exist_ok=True)
        qr_path_jpg = os.path.join(qr_output_dir, f"{student_id_hash}.jpg")
        img.save(qr_path_jpg, format="JPEG", quality=60, optimize=True)

        # Download and validate profile photo
        profile_photo_path = None
        photo_path = profile.get('Photo', '').strip()
        url = f"https://pod.nptel.ac.in/{signedurl_path}{photo_path}"
        # print(f"[INFO] Fetching photo for {email}: {url}")

        try:
            if photo_path and not photo_path.lower().endswith("default"):
                response = requests.get(url, stream=True, timeout=20)
                if response.status_code == 200 and 'image' in response.headers.get('Content-Type', ''):
                    try:
                        photo_img = Image.open(response.raw).convert("RGB")
                        profile_photo_path = os.path.join(qr_output_dir, f"{student_id_hash}_profile.jpg")
                        photo_img.save(profile_photo_path, format="JPEG", quality=60, optimize=True)
                    except Exception as e:
                        print(f"[ERROR] Cannot process image for {email}: {e}")
                else:
                    print(f"[WARNING] Invalid image or content type for {email}")
            else:
                print(f"[WARNING] No photo path for {email}")
        except Exception as e:
            print(f"[ERROR] Exception while downloading photo for {email}: {e}")

        if profile_photo_path is None or not os.path.exists(profile_photo_path):
            print(f"[SKIP] Admission letter skipped for {email} (Missing or invalid profile photo)")
            continue

        # Begin PDF generation
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=letter)
        can.setFont('Helvetica', 11)
        can.drawString(73, 485, name)
        can.drawString(101, 371, name)
        can.drawString(73, 465, email)
        today = date.today()
        can.drawString(463, 630, today.strftime("%d %B %Y"))
        can.drawString(400, 250, "May 2025, September ")
        can.drawString(71, 230, "2025 and January 2026.")

        # Draw profile photo
        try:
            if profile_photo_path and os.path.exists(profile_photo_path):
                can.drawImage(profile_photo_path, 450, 520, width=90, height=90, preserveAspectRatio=True, mask='auto')
        except Exception as e:
            print(f"[WARNING] Failed to draw profile photo for {email}: {e}")

        # Draw QR code
        can.drawImage(qr_path_jpg, 470, 450, width=50, height=50, preserveAspectRatio=True, mask='auto')
        can.save()

        # Merge and save final PDF
        packet.seek(0)
        new_pdf = PdfReader(packet)
        existing_pdf = PdfReader(open(IN_FILEPATH, "rb"))
        output = PdfWriter()
        page = existing_pdf.pages[0]
        page.merge_page(new_pdf.pages[0])
        output.add_page(page)

        out_dir = os.path.join(file_data_path, "ADMISSION_LETTER")
        os.makedirs(out_dir, exist_ok=True)
        OUT_FILEPATH = os.path.join(out_dir, f"{account_id}.pdf")
        with open(OUT_FILEPATH, "wb") as outputStream:
            output.write(outputStream)

        # print(f"[SUCCESS] Generated letter for {email}")

    source_path = os.path.join(file_data_path, "ADMISSION_LETTER", "*")
    destination_path = destination_path+"STUDENT_DOCUMENTS/ADMISSION_LETTER/"+term_code+"/"
    file_move_to_cloud(source_path, destination_path)
   
    for index, row in results.iterrows():
        url="/admin-api/student-document/create" 
        student_document_verification_hash=get_id_hash(account_id, student_document_type, student_docs_hash_key_secret)
    
        payload = {
            "meta": {"timestamp": ""},
            "data": {
                "account_id": row['account_id'],
                "term_code": term_code,
                "student_document_type": "ADMISSION_LETTER",
                "student_document_name": "ADMISSION LETTER",
                "student_document_file_name": "STUDENT_DOCUMENTS/ADMISSION_LETTER/"+term_code+"/"+str(row['account_id'])+".pdf",
                "student_document_date": (date.today().strftime("%Y-%m-%d")),
                "student_document_hosting_type": "GOOGLE_CLOUD_STORAGE" ,
                "student_document_verification_hash":student_document_verification_hash
            }
        } 
        workflow_api_call(program,payload,url,"status_code") 


                
#LOGIC FUNCTION END

#MAIN FUNCTION
def main(term_code,dad_qualifier_term_code):
    # Module  1 :  Payment Consolidation
    # payment_consolidation(configfile)

    for program in programs:
        
        print(program)
    #     # Initialize BigQuery Client
        client = init_bigquery_client(program)
        db = "PRODUCTION_DS_WAREHOUSE" if program == "DS" else "PRODUCTION_DATABASE"
        table_name = "DiplomaJoiningApplication" if program == "DAD" else "JoiningApplication"
        term_code = dad_qualifier_term_code if program == "DAD" else term_code
        template = os.path.join( "Input", f"{program}_QUALIFIER_FEE_RECEIPT.pdf")
        
        destination_path = {
            "DS": "gs://online-degree-app-production-documents/",
            "DAD": "gs://diploma-app-production-documents/",
            "ES": "gs://es-app-project-production-documents/",
            "WMT": "gs://wmt-app-project-production-documents/"
        }.get(program, "")
        
        signedurl_path = {
            "DS": "url/",
            "DAD": "diplomasignedurl/",
            "ES": "essignedurl/",
            "WMT": "wmtsignedurl/"
        }.get(program, "")
        
        qr_path = {
            "DS": "https://ds.study.iitm.ac.in/",
            "DAD": "https://app.diploma.iitm.ac.in/",
            "ES": "https://es-app-project.el.r.appspot.com/",
            "WMT": "https://wmt-app-project.el.r.appspot.com/"
        }.get(program, "")
        
        logging.info(f"Executing modules for {program}")
        
        logging.info(f"reapply_submitted for {program}")
        reapply_submitted(queryfile,program,db,term_code,client)
        
        logging.info(f"forceful_submision for {program}")
        forceful_submision(queryfile,program,db,term_code,client)
        
        logging.info(f"forceful_provisional_approved for {program}")
        forceful_provisional_approved(queryfile, program, db, client)
        
        logging.info(f"QF_student_current_level_sync for {program}")
        # qf_student_current_level_sync(program, client, db, queryfile,table_name)
        
        logging.info(f"qualifier_student_current_level_sync for {program}")
        # qualifier_student_current_level_sync(program, client, db, queryfile,table_name)
        
        logging.info(f"qualifier_student_status_sync for {program}")
        # qualifier_student_status_sync(program, client, db, queryfile,table_name)
        
        logging.info(f"student_profile_photo_sync for {program}")
        # student_profile_photo_sync(queryfile, program, db, client, table_name, destination_path)
        
        # logging.info(f"fee_receipt_generation for {program}")
        # fee_receipt_generation(queryfile,program,db,term_code,client,table_name,destination_path,template,file_data_path)
        
        
        # close_abandoned_sc_remove(queryfile,program,db,term_code,client)
        # admission_letter_generation(queryfile,program,db,term_code,client,table_name,destination_path,file_data_path,signedurl_path,qr_path)
        
        #need to write
        # incorrect_seek_url_sc_remove_and_add(queryfile,program,db,term_code,client)
       
    logging.info("Main execution completed")
          

if __name__ == "__main__":
    main(term_code,dad_qualifier_term_code) 
    end_time = datetime.now()
    execution_time = end_time - start_time 
    print(f"Execution Time: {execution_time}")