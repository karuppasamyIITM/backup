import logging
import os
import sys
import yaml
from google.cloud import bigquery
import pandas as pd
import requests
import subprocess
# Set up logging
log_file = "execution_log.log"
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s", handlers=[
    logging.FileHandler(log_file),
    logging.StreamHandler(sys.stdout)
])

programs = ["DAD"]
configfile = yaml.safe_load(open('C:/ksams/API/Learning/PodInternalApp/config.yaml'))
# Load queries from YAML file
queryfile_path = 'C:/ksams/AllConfig/Query/query.yaml'
if not os.path.exists(queryfile_path):
    logging.error(f"Query YAML file not found at {queryfile_path}")
    sys.exit(1)

with open(queryfile_path, 'r') as f:
    queryfile = yaml.safe_load(f)

# Function to initialize BigQuery Client
def init_bigquery_client(program):
    key_path = f'C:/ksams/AllConfig/Bigquery/{program}_BIGQUERY.json'
    if not os.path.exists(key_path):
        logging.error(f"BigQuery service account file not found at {key_path}")
        sys.exit(1)
    return bigquery.Client.from_service_account_json(key_path)

# Function to query BigQuery
def query_bigquery(client, query):
    query_job = client.query(query)
    results = query_job.result()
    return pd.DataFrame([dict(row) for row in results])

def file_copy_to_cloud(source_path, destination_path):
    command = ["gsutil", "cp", source_path, destination_path]
    try:
        logging.info("Moving files to Google Cloud Storage...")
        subprocess.run(command, check=True, shell=True)
        logging.info("Files moved successfully!")
    except subprocess.CalledProcessError as e:
        logging.error(f"Error occurred while moving files: {e}")
        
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
        
        
def student_profile_photo_sync(program, client, db, queryfile,destination_path):
    table_name = "DiplomaJoiningApplication" if program == "DAD" else "JoiningApplication"
    query = str(queryfile['BIGQUERY_STUDENT_PROFILE_PHOTO_SYNC_QUERY']).format(db=db,program=program,table_name=table_name)
    print(query)
    results = query_bigquery(client, query)
    for index, row in results.iterrows():
        url="/admin-api/account-details/update"
        payload ={	"meta": {
        		"timestamp": ""
         	},
         	"data": {
            		"account_id": row['account_id'],  
            		"official_picture": "STUDENT_PROFILES/"+row['file_name']
         	}
        } 
        workflow_api_call(program,payload,url)
        file_copy_to_cloud(destination_path+row['document_url'],destination_path+"STUDENT_PROFILES/"+row['file_name'])

def main():
    for program in programs:
        logging.info(f"Processing for program: {program}")
        # Initialize BigQuery Client
        client = init_bigquery_client(program)
        db = "PRODUCTION_DS_WAREHOUSE" if program == "DS" else "PRODUCTION_DATABASE"
        
        if program=="DS":
            destination_path = "gs://online-degree-app-production-documents/"   
        elif program=="DAD":
            destination_path = "gs://diploma-app-production-documents/"  
        elif program=="ES":
            destination_path = "gs://es-app-project-production-documents/"  
        elif program=="WMT":
            destination_path = "gs://wmt-app-project-production-documents/"
            
        student_profile_photo_sync(program, client, db, queryfile,destination_path)

if __name__ == "__main__":
    main()
