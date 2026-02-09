import requests
import pandas as pd
import yaml
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm   # ⭐ progress bar

# ---------------- CONFIG ---------------- #
configfile = yaml.safe_load(open('C:/ksams/AllConfig/EntityApi/config.yaml'))

INPUT_FILE = "C:/Users/karup/Downloads/UC - Sheet1.csv"
API_URL = "/admin-api/student-marks/upsert"
MAX_WORKERS = 10

# ---------------- HELPERS ---------------- #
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


def get_api_details(program):
    mapping = {
        "DS": ("DS_URL", "DS_API_KEY"),
        "DAD": ("DAD_URL", "DAD_API_KEY"),
        "ES": ("ES_URL", "ES_API_KEY"),
        "WMT": ("WMT_URL", "WMT_API_KEY"),
    }
    if program not in mapping:
        raise ValueError(f"Invalid program: {program}")

    url_key, api_key = mapping[program]
    return configfile[url_key], configfile[api_key]


def get_account_id(email, program):
    baseurl, apikey = get_api_details(program)
    url = baseurl + "/admin-api/account-details/get"

    payload = {
        "meta": {"timestamp": ""},
        "data": {"type": "email", "find": email}
    }

    headers = {
        "Content-Type": "application/json",
        "x-api-key": apikey
    }

    response = requests.post(url, json=payload, headers=headers, timeout=15)
    response.raise_for_status()

    r = response.json()
    return r["data"]["id"]


# ---------------- WORKER FUNCTION ---------------- #
def process_row(index, row):
    try:
        program = row["program"]
        email = row["email"]

        baseurl, apikey = get_api_details(program)
        # account_id = get_account_id(email, program)

        # payload = {
        #     "meta": {"timestamp": ""},
        #     "data": {
        #         "account_id": account_id,
        #         "student_status": row["student_status"],
        #         "student_email": row["student_email"],
        #         "roll_number": row["roll_number"]
        #     }
        # }
        # payload = {
        #     "meta": {"timestamp": ""},
        #     "data": {
        #         "account_id": account_id,
        #         "program_type": "IITM_BS_DSA",
        #          "term_code": "F3-2025",
        #          "level": "DEGREE",
        #          "config_key": "ALUMNI_FEE_INFO",
        #          "config_group": "FEE",
        #          "config_value": "PAID",
        #          "description": "updated from office"
        #     }
        # }
        # payload = {
        #     "meta": {"timestamp": ""},
        #     "data": {
        #         "account_id": account_id,
        #         "student_status":  "FORCED_TO_QUIT"
        #     }
        # }
        
        payload =  {
                 	"meta": {
                		"timestamp": ""
                 	},
                 	"data": {
                    "email": row["email"],
                		"term_code": row["term_code"],
                		"test_code": row["test_code"],
                    "project_course_code": row["course_code"],
                      "marks_calculation_type": row["marks_calculation_type"], 
                		"marks": row["marks"],
                		"grade":  row["grade"],
                		"result": row["result"],
                    "marks_min": 0,
            		    "marks_max": 100,
                    "force":1
                 	}
            }
        
        # payload =   {
        # 	"meta": {
        # 		"timestamp": ""
        # 	},
        # 	"data": {
        # 		"account_id": account_id,
        # 		"applied_for": "IITM_BS_DSA" 
        # 	}
        # }
        
        

        payload = convert_numpy(payload)
        print(payload)
        headers = {
            "Content-Type": "application/json",
            "x-api-key": apikey
        }

        response = requests.post(
            baseurl + API_URL,
            json=payload,
            headers=headers,
            timeout=20
        )

        resp_json = response.json() if response.content else {}

        if response.status_code == 200:
            return index, "Success", resp_json.get("message", "OK")
        else:
            return index, f"Failed ({response.status_code})", resp_json.get("error", {}).get("message", "Unknown error")

    except requests.exceptions.HTTPError as e:
        return index, "HTTP Error", str(e)

    except Exception as e:
        return index, "Exception", str(e)


# ---------------- MAIN ---------------- #
df = pd.read_csv(INPUT_FILE, encoding="utf-8")

df["status"] = ""
df["message"] = ""

results = []

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = [
        executor.submit(process_row, idx, row)
        for idx, row in df.iterrows()
    ]

    # ⭐ Progress bar here
    for future in tqdm(
        as_completed(futures),
        total=len(futures),
        desc="Updating student status",
        unit="student"
    ):
        results.append(future.result())

# ---------------- UPDATE DATAFRAME ---------------- #
for idx, status, message in results:
    df.at[idx, "status"] = status
    df.at[idx, "message"] = message

# ---------------- SAVE ---------------- #
df.to_csv(INPUT_FILE, index=False, encoding="utf-8")

print("✅ Multithreaded student status update completed")
