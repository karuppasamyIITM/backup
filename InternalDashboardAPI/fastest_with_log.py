
import pandas as pd
import json
import requests
import uuid
import multiprocessing
import time
import logging
import os
import datetime
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import partial

NUM_PROCESSES = multiprocessing.cpu_count()
# NUM_PROCESSES = 6  # Set a fixed number of processes



# Set up logging
log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(log_dir, exist_ok=True)

log_filename = os.path.join(log_dir, f"api_process_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

# Configure logging to write to both file and console
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Get MAC address
mac = ':'.join(['{:02x}'.format((uuid.getnode() >> ele) & 0xff)
                for ele in range(40, -1, -8)])

# API configuration
# apitype = input("Enter The API Type : ")
apitype = "StudentMarks"
# apikey = input("Enter The API Key : ")
apikey = "MjU0Nzg4ODk3MzgxODE4Mzg3MDAyMDY="  #pk api key  NDQyODcyNDI1NDczMDE3NDQ2ODI1NzU=
# secretnumber = input("Enter The OTP. : ")
secretnumber = "17947256775"  #pk otp
# csv_url = input("Enter The CSV File Path : ")
csv_url = "C:/Users/karup/Downloads/ES_CGPA - ADDED.csv"

url = "https://internalapp.nptel.ac.in/POD/API/AddInternalApi.php"

headers = {
    "Content-Type": "application/json",
    "Cache-Control": "no-cache"
}

def process_row(row_data, csv_fields):
    idx, row = row_data
    try:
        # Skip the row if all values are empty or NaN
        if row.isnull().all():
            message = f"Row {idx+1} skipped because it's empty."
            logger.info(message)
            return message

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
                payload[field] = value

        logger.debug(f"Row {idx+1}: Sending payload: {json.dumps(payload)}")
        
        print(payload)
        response = requests.post(url, headers=headers, json=payload)
        message = f"Row {idx+1}: Status {response.status_code} - {response.text}"
        logger.info(message)
        return message
    except Exception as e:
        message = f"Row {idx+1} failed with error: {e}"
        logger.error(message, exc_info=True)
        return message

def main():
    try:
        logger.info(f"Starting API process with file: {csv_url}")
        logger.info(f"API Type: {apitype}")
        
        # Check if the CSV file exists
        if not os.path.exists(csv_url.replace('"','')):
            logger.error(f"CSV file not found: {csv_url}")
            print(f"Error: CSV file not found: {csv_url}")
            return
            
        # Read CSV file
        logger.info(f"Reading CSV file: {csv_url}")
        try:
            csv = pd.read_csv(csv_url.replace('"',''))
            logger.info(f"Successfully read CSV with {len(csv)} rows")
        except Exception as e:
            logger.error(f"Failed to read CSV file: {e}", exc_info=True)
            print(f"Error: Failed to read CSV file: {e}")
            return
        
        # Get all CSV headers
        csv_fields = csv.columns.tolist()
        logger.info(f"CSV fields: {', '.join(csv_fields)}")
        
        # Create row data with index for processing
        rows_with_index = list(enumerate(csv.iterrows()))
        row_data = [(idx, row[1]) for idx, row in rows_with_index]  # row[1] contains the Series
        
        # Set the number of processes to use
        num_processes = min(NUM_PROCESSES, len(row_data))
        logger.info(f"Using {num_processes} processes to process {len(row_data)} rows")
        print(f"Using {num_processes} processes to process {len(row_data)} rows")
        
        # Process rows in parallel
        with ProcessPoolExecutor(max_workers=num_processes) as executor:
            process_func = partial(process_row, csv_fields=csv_fields)
            futures = [executor.submit(process_func, row) for row in row_data]
            
            for future in as_completed(futures):
                result = future.result()
                # No need to print here as the logger in process_row already handles it
    except Exception as e:
        logger.critical(f"Unexpected error in main process: {e}", exc_info=True)
        print(f"Critical error: {e}")

if __name__ == "__main__":
    try:
        logger.info("=" * 50)
        logger.info("Script execution started")
        logger.info("=" * 50)
        
        start_time = time.time()
        main()
        elapsed_time = time.time() - start_time
        
        logger.info("=" * 50)
        logger.info(f"Script execution completed. Total execution time: {elapsed_time:.2f} seconds")
        logger.info("=" * 50)
        print(f"\nTotal execution time: {elapsed_time:.2f} seconds")
        print(f"Log file created at: {log_filename}")
    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
        print(f"Fatal error: {e}")
        print(f"See log for details: {log_filename}")