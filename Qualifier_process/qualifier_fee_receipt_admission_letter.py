import requests
import logging
import io
import sys
import yaml
import pandas as pd
from datetime import datetime, date
from google.cloud import bigquery
from PyPDF2 import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import subprocess
import os
import re
import hashlib
import qrcode
from PyPDF2 import PdfFileWriter, PdfFileReader
import json
import pywhatkit as kit
import yagmail

log_file = "execution_log.log"
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s", handlers=[
    logging.FileHandler(log_file),
    logging.StreamHandler(sys.stdout)
])

start_time = datetime.now()
logging.info("Execution started.")


#INPUT
program = "DS"
term_code = "F2-2025"
whatsapp_msg=""
file_data_path = r"C:\ksams\API\Automation\Qualifier_process/"
APPLICATION_SUMMARY = file_data_path+"APPLICATION_SUMMARY/APPLICATION_SUMMARY.xlsx"
template = os.path.join( "Input", f"{program}_QUALIFIER_FEE_RECEIPT.pdf")
NEW_PAGE_INDEX = 1
destination_path = "gs://online-degree-app-production-documents/FEE_RECEIPT/" + term_code + "/"
key_path = f"C:\ksams\AllConfig\Bigquery\{program}_BIGQUERY.json"

if program=="DS":
    destination_path = "gs://online-degree-app-production-documents/"
    student_id_url_template = "https://app.onlinedegree.iitm.ac.in/document_verification/{student_id_hash}" 
    prefix=""
elif program=="DAD":
    destination_path = "gs://diploma-app-production-documents/"
    student_id_url_template="https://app.diploma.iitm.ac.in/document_verification/{student_id_hash}"
    prefix="dad_"
elif program=="ES":
    destination_path = "gs://es-app-project-production-documents/"
    student_id_url_template="https://es-app-project.el.r.appspot.com/document_verification/{student_id_hash}" 
    prefix="es_"
elif program=="WMT":
    destination_path = "gs://wmt-app-project-production-documents/"
    
    
FIRST_TERM = ("F1", 2021)
TERM_PATTERN = re.compile(r"(?P<term>F[1-3])-?(?P<year>\d{4})")
    
configfile = yaml.safe_load(open('C:/ksams/API/Learning/PodInternalApp/config.yaml'))
queryfile = yaml.safe_load(open('C:/ksams/AllConfig/Query/query.yaml'))
client = bigquery.Client.from_service_account_json(key_path)
#######

def add_student_document(program, account_id, term_code, configfile, application_type, application_id,student_document_type,student_document_file_name,url):
    logging.info(f"Adding student document for application ID: {application_id}")
    payload = {
        "meta": {"timestamp": ""},
        "data": {
            "account_id": account_id,
            "term_code": term_code,
            "student_document_type": student_document_type,
            "student_document_name": term_code + " " +application_type + " " +student_document_type,
            "student_document_file_name": student_document_file_name+"/"+term_code+"/"+str(application_id)+".pdf",
            "student_document_date": (date.today().strftime("%Y-%m-%d")),
            "student_document_hosting_type": "GOOGLE_CLOUD_STORAGE" 
        }
    } 
    workflow_api_call(program,payload,url)
    
    
def workflow_api_call(program,payload,url):
    if program == "DS":
        baseurl = configfile['DS_URL'] + url
        apikey = configfile['DS_API_KEY']
    elif program == "DAD":
        baseurl = configfile['DAD_URL'] + url
        apikey = configfile['DAD_API_KEY']
    elif program == "ES":
        baseurl = configfile['ES_URL'] + url
        apikey = configfile['ES_API_KEY']
    elif program == "WMT":
        baseurl = configfile['WMT_URL'] + url
        apikey = configfile['WMT_API_KEY']
    
    headers = {
        "Content-Type": "application/json",
        "x-api-key": apikey
    }
    
    try:
        response = requests.request("POST", baseurl, json=payload, headers=headers)
        logging.info(f"{response.status_code}")
        return f" {response.status_code}"
    except Exception as e:
        logging.error(f"Error : {e}")
        raise


def query_bigquery(client, query):
    try:
        logging.info("Running BigQuery query...")
        query_job = client.query(query)
        results = query_job.result()
        data = pd.DataFrame([dict(row) for row in results])
        logging.info(f"BigQuery query executed successfully. Fetched {len(data)} records.")
        return data
    except Exception as e:
        logging.error(f"Error querying BigQuery: {e}")
        raise
        
        
def file_move_to_cloud(source_path, destination_path):
    command = ["gsutil", "mv", source_path, destination_path]
    try:
        logging.info("Moving files to Google Cloud Storage...")
        subprocess.run(command, check=True, shell=True)
        logging.info("Files moved successfully!")
    except subprocess.CalledProcessError as e:
        logging.error(f"Error occurred while moving files: {e}")
  
    
def get_id_hash(account_id,student_document_type,student_docs_hash_key_secret):
    key = str(account_id[:-1]) + str(student_document_type) + str(student_docs_hash_key_secret)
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
    
  
    
  
#MODULE 1 - RASORPAY SYNC
whatsapp_msg+="RASORPAY SYNC DONE, "
    
#MODULE 2 : QUALIFIER/REATTEMPT FEE RECEIPT
whatsapp_msg+="FEE RECEIPT GIVEN, "
logging.info("Starting query FEE RECEIPT to fetch student document data from BigQuery.")
query = str(queryfile['BIGQUERY_FEE_RECEIPT_QUERY']).format(term_code=term_code)
fee_receipt_results = query_bigquery(client, query)

for index, row in fee_receipt_results.iterrows():
    packet = io.BytesIO()
    
    can = canvas.Canvas(packet, pagesize=letter)
    can.setFont('Helvetica', 6)
    can.drawString(95, 277, str(row['application_id']))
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

    output_filepath = os.path.join(file_data_path, "RECEIPT", f"{row['application_id']}.pdf")
    with open(output_filepath, "wb") as outputStream:
        output.write(outputStream)

    logging.info(f"Generated PDF: {output_filepath}")
     
    add_student_document(program, row['account_id'], term_code, configfile, row['application_type'], row['application_id'],"RECEIPT","FEE_RECEIPT","/admin-api/student-document/create")


source_path = os.path.join(file_data_path, "RECEIPT", "*")
destination_path = "gs://online-degree-app-production-documents/FEE_RECEIPT/"+term_code+"/"
file_move_to_cloud(source_path, destination_path)

# #MODULE 3 : ADMISSION LETTER
whatsapp_msg+="ADMISSION LETTER GIVEN, "

output_data = []
student_docs_hash_key_secret = "8462gfgf73t87365geytfuy8736"
student_document_type = "ADMISSION_LETTER"
logging.info("Starting query ADMISSION LETTER to fetch student document data from BigQuery.")

# Assuming queryfile['BIGQUERY_ADMISSION_LETTER_QUERY'] is defined elsewhere
query = str(queryfile['BIGQUERY_ADMISSION_LETTER_QUERY']).format(term_code=term_code)
print(query)
admision_letter_sd_results = query_bigquery(client, query)

for index, row in admision_letter_sd_results.iterrows():
    
    year_12th_pass = row['year_of_passing']
    account_id = row['account_id'] 
    # Initializing valid_term based on qualifier
    if row['QUALIFIER'] == 101:
        valid_term = 0
    elif row['QUALIFIER'] != 101 and row['QUALIFIER_ELIGIBLE_WEEK'] == 3:
        valid_term = 1
    elif row['QUALIFIER'] != 101 and row['QUALIFIER_ELIGIBLE_WEEK'] < 3 and row['QUALIFIER2'] is None:
        valid_term = 0
    elif row['QUALIFIER'] != 101 and row['QUALIFIER_ELIGIBLE_WEEK'] < 3 and row['QUALIFIER2'] is not None:
        valid_term = 1

    # Process qualified year and calculate valid_term
    _, qualified_year = term_code.split("-")
    qualified_year = int(qualified_year)
    
    if year_12th_pass - qualified_year == 0:
        valid_term += get_term_order_code(get_term_order_code(f"F2-{year_12th_pass}") + 2)
        IN_FILEPATH = file_data_path + "INPUT/" + program + "_REGULAR_ADMISSION_LETTER.pdf"
    elif year_12th_pass - qualified_year == 1:
        valid_term += get_term_order_code(get_term_order_code(f"F2-{year_12th_pass}") + 2)
        IN_FILEPATH = file_data_path + "INPUT/" + program + "_11_ADMISSION_LETTER.pdf"
    else:
        valid_term += get_term_order_code(get_term_order_code(term_code) + 2)
        IN_FILEPATH = file_data_path + "INPUT/" + program + "_REGULAR_ADMISSION_LETTER.pdf"
        
    # Special case for QUALIFIER == 101 (JEE)
    if row['QUALIFIER'] == 101:
        IN_FILEPATH = file_data_path + "INPUT/" + program + "_JEE_ADMISSION_LETTER.pdf"

    # Add relevant information to output list (row['email'], IN_FILEPATH, and valid_term)
    output_data.append({
        'email': row['email'],  # Here you can add other row fields if needed
        'IN_FILEPATH': IN_FILEPATH,
        'valid_term': valid_term
    })

# # Convert the output data to a DataFrame
output_df = pd.DataFrame(output_data)

# # Print DataFrame for debugging
print(output_df)

# # Write DataFrame to CSV
output_df.to_csv('output.csv', index=False)

#MODULE 4 :  FORCE FUL SUBMISSION
whatsapp_msg+="FORCE FUL SUBMISSION DONE, "
query = str(queryfile['BIGQUERY_FORCEFUL_SUBMISSION_QUERY']).format(term_code=term_code)
forceful_submission_results = query_bigquery(client, query)
for index, row in forceful_submission_results.iterrows(): 
    url="/admin-api/application/submit"
    payload ={	"meta": {
    		"timestamp": ""
     	},
     	"data": {
        		"account_id": row['account_id'],  
        		"application_id": row['application_id'],
                "force":1
     	}
    }
    workflow_api_call(program,payload,url)
    
#MODULE5 : WAITING FOR DOCUMENT VERIFICATION
whatsapp_msg+="WAITING FOR DOCUMENT VERIFICATION LIST SHARED, "
query = str(queryfile['BIGQUERY_WAITING_FOR_DOCUMENT_VERIFICATION_QUERY']).format(term_code=term_code,program=program)
waiting_for_document_verifiaction_results = query_bigquery(client, query) 
for col in waiting_for_document_verifiaction_results.select_dtypes(include=['datetime64[ns, UTC]', 'datetime64[ns]']):
    waiting_for_document_verifiaction_results[col] = waiting_for_document_verifiaction_results[col].dt.tz_localize(None)

sheet_name = 'DOCUMENT_VERIFICATION'
try:
    existing_data = pd.read_excel(APPLICATION_SUMMARY, sheet_name=sheet_name)
    updated_data = existing_data.append(waiting_for_document_verifiaction_results, ignore_index=True)
    with pd.ExcelWriter(APPLICATION_SUMMARY, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
        updated_data.to_excel(writer, sheet_name=sheet_name, index=False)
except FileNotFoundError:
    with pd.ExcelWriter(APPLICATION_SUMMARY, engine='openpyxl') as writer:
        waiting_for_document_verifiaction_results.to_excel(writer, sheet_name=sheet_name, index=False)
        

#MODULE 6 : APPLICATION_SUMMARY
query = str(queryfile['BIGQUERY_APPLICATION_SUMMARY_QUERY']).format(term_code=term_code,program=program)
application_summary_results = query_bigquery(client, query) 
for col in application_summary_results.select_dtypes(include=['datetime64[ns, UTC]', 'datetime64[ns]']):
    application_summary_results[col] = application_summary_results[col].dt.tz_localize(None)


sheet_name = 'APPLICATION_SUMMARY'
try:
    existing_data = pd.read_excel(APPLICATION_SUMMARY, sheet_name=sheet_name)
    updated_data = existing_data.append(application_summary_results, ignore_index=True)
    with pd.ExcelWriter(APPLICATION_SUMMARY, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
        updated_data.to_excel(writer, sheet_name=sheet_name, index=False)
except FileNotFoundError:
    with pd.ExcelWriter(APPLICATION_SUMMARY, engine='openpyxl') as writer:
        application_summary_results.to_excel(writer, sheet_name=sheet_name, index=False)


    
end_time = datetime.now()
execution_time = end_time - start_time
logging.info(f"Execution completed in {execution_time}.")
print(f"Execution Time: {execution_time}")