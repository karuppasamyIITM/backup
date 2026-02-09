import logging
from google.cloud import bigquery
import pandas as pd
import sys
import yaml
import numpy as np
import subprocess

# Configure logging
log_file = "execution_log.log"

# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s - %(levelname)s - %(message)s",
#     handlers=[logging.FileHandler(log_file)],
# )

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)],
)


# Define exam parameters
QUALIFIER_PRECEDCTION = 0
programs = ["ES", "DS", "DAD"]  # List of programs
shift = ["AN"]  # ["FN", "AN"]  # Exam shifts
city_code_start = {
    "AN": 100
}  # {"FN": 100, "AN": 300}  # Starting city codes for shifts
exam = "QUIZ2"
term_code = "F2-2025"  # Term code
dad_qualifier_term_code = "F2-2025"  # DAD qualifier term code
exam_date = "2025-08-01"  # Exam date
pen_paper_subject = ["EE4001", "MA2101", "EE2102", "EE3101", "EE3103"]
graph_subject = ["CS3003"]
audio_question_subject = []
# Load external CSV data for city and test center mapping
logging.info("Loading external CSV data")
city_change = pd.read_csv(
    "https://docs.google.com/spreadsheets/d/e/2PACX-1vQJnDcOoSnpZY-Yfvw49Mnl8FYEfqlym8PqXJk751h9cuVSiPXbdbwLzv1hnWH39MeuLVgBR0jDnNhK/pub?gid=0&single=true&output=csv"
)
tc_code_zone = pd.read_csv(
    "https://docs.google.com/spreadsheets/d/e/2PACX-1vQJnDcOoSnpZY-Yfvw49Mnl8FYEfqlym8PqXJk751h9cuVSiPXbdbwLzv1hnWH39MeuLVgBR0jDnNhK/pub?gid=2061116253&single=true&output=csv"
)
course_list = pd.read_csv(
    "https://docs.google.com/spreadsheets/d/e/2PACX-1vQJnDcOoSnpZY-Yfvw49Mnl8FYEfqlym8PqXJk751h9cuVSiPXbdbwLzv1hnWH39MeuLVgBR0jDnNhK/pub?gid=1022517771&single=true&output=csv"
)
# Load and process test center details
# logging.info("Loading test center details")
# global tc_details
# tc_details = pd.read_csv(
#     "C:/ksams/API/Automation/TCS/CSV/TC_DETAILS.csv"
# )
# List of applicable courses for the exam
applicable_course_in_exam = ['CS1001','HS1001','MA1001','MA1002','HS1002','MA1003','MA1004','CS2001','CS2002','CS2003','CS2004','MS2001','MS2002','CS2005','CS2006','CS2007','CS3001','CS3002','CS3003','CS3004','GN3001','CS5003','MS3033','BT4001','CS5001','EE4001','MS4002','MS3002','MA3014','CS4021','MS4023','CS3031','DA5013','DA5002','DA5003','HS1101','EE1101','MA1101','HS1102','EE1102','EE1103','CS2101','MA2101','EE2101','EE2102','EE3101','EE2103','EE3102','EE3103','EE4104','EE3104','EE4102','GN3001','CS1001','HS1001','MA1001','MA1002','HS1101','EE1101','MA1101'
]

# Convert list to string format for queries
applicable_course_in_exam_str = ", ".join(
    [f"'{course}'" for course in applicable_course_in_exam]
)

# List of applicable course registration types
applicable_course_registration_type_in_exam = [
    "REPEAT_FULL_COURSE",
    "NEW_COURSE",
    "IMPROVEMENT",
]
applicable_course_registration_type_in_exam_str = ", ".join(
    [f"'{course}'" for course in applicable_course_registration_type_in_exam]
)

# Load query file
try:
    queryfile = yaml.safe_load(open("C:/ksams/AllConfig/Query/query - Copy.yaml"))
    logging.info("Successfully loaded query.yaml.")
except Exception as e:
    logging.error(f"Error loading query.yaml: {e}")
    sys.exit(1)


def init_bigquery_client(program):
    """
    Initialize BigQuery client for the given program.
    """
    key_path = f"C:/ksams/AllConfig/Bigquery/{program}_BIGQUERY.json"
    try:
        client = bigquery.Client.from_service_account_json(key_path)
        logging.info(f"BigQuery client initialized for program {program}.")
        return client
    except Exception as e:
        logging.error(f"Error initializing BigQuery client for {program}: {e}")
        return None


def query_bigquery(client, query):
    """
    Execute a BigQuery query and return results as a Pandas DataFrame.
    """
    try:
        logging.info("Executing BigQuery query...")
        query_job = client.query(query)  # Execute query
        results = query_job.result()  # Get results
        # print(query)
        # Convert results to DataFrame
        data = (
            pd.DataFrame([dict(row) for row in results])
            if results.total_rows > 0
            else pd.DataFrame()
        )
        logging.info(f"Query executed successfully. Retrieved {len(data)} rows.")
        return data
    except Exception as e:
        logging.error(f"Query execution failed: {e}")
        logging.error(f"Failed Query: {query}")
        return pd.DataFrame()


def merge_results(email_course_dict, email_exam_city_dict):
    """
    Merge two dictionaries containing email-based course and exam city information.
    """
    logging.info("Merging email-based course and exam city data...")
    merged_dict = {}
    for email, course_codes in email_course_dict.items():
        merged_dict[email] = {
            "course_codes": course_codes,
            "exam_city_codes": email_exam_city_dict.get(email, []),
        }
    logging.info(f"Merging complete. Processed {len(merged_dict)} entries.")
    return merged_dict


import logging


def process_program_data(
    program, client, db, term_code, exam, dad_qualifier_term_code, queryfile, table_name
):
    """
    Processes student program data by querying BigQuery and merging results for course and exam city allocation.
    """
    logging.info(f"Processing program data for {program} - {exam}")

    # Fetch applicable courses based on the exam type
    if exam in ["QUIZ1", "QUIZ2"]:
        query = str(
            queryfile["HALLTICKET_ALLOCATION"]["STUDENT_COURSE_APPLICABLE_COURSE_QUERY"]
        ).format(
            term_code=term_code,
            db=db,
            applicable_course_in_exam_str=applicable_course_in_exam_str,
            applicable_course_registration_type_in_exam_str=applicable_course_registration_type_in_exam_str,
        )
    elif exam in ["EXAM"]:
        query = str(
            queryfile["HALLTICKET_ALLOCATION"]["ELIGIBLE_AND_APPLICABLE_COURSE_QUERY"]
        ).format(
            term_code=term_code,
            db=db,
            applicable_course_in_exam_str=applicable_course_in_exam_str,
        )

    logging.debug("Executing BigQuery for course applicability.")
    sc_results = query_bigquery(client, query)
    email_course_dict = sc_results.groupby("email")["course_code"].apply(list).to_dict()
    emails_to_pass = list(email_course_dict.keys())
    emails_to_pass_str = ", ".join([f"'{email}'" for email in emails_to_pass])

    # Fetch student exam city information
    logging.debug("Fetching student exam city information.")
    query = str(queryfile["HALLTICKET_ALLOCATION"]["TERM_STUDENT_CITY_QUERY"]).format(
        term_code=term_code, db=db, exam=exam, emails_to_pass_str=emails_to_pass_str
    )
    # print(query)
    sec_results = query_bigquery(client, query)

    email_exam_city_dict = (
        sec_results.groupby("email")["exam_city_code"].apply(list).to_dict()
    )

    # Merge course and city results
    logging.debug("Merging course and city data.")
    merged_dict = merge_results(email_course_dict, email_exam_city_dict)

    # Process additional queries for specific programs and exams
    if (program in ["DS", "ES"]) and exam in ["QUIZ1", "QUIZ2"]:
        logging.info(
            f"Processing additional student city queries for {program} - {exam}"
        )
        if exam == "QUIZ1":
            if QUALIFIER_PRECEDCTION == 1:
                query = str(
                    queryfile["HALLTICKET_ALLOCATION"][
                        "QUALIFIER_WITHOUT_JEE_TEMP_STUDENT_CITY_QUERY"
                    ]
                ).format(term_code=term_code, db=db, table_name=table_name)
            else:
                query = str(
                    queryfile["HALLTICKET_ALLOCATION"]["QUALIFIER_STUDENT_CITY_QUERY"]
                ).format(term_code=term_code, db=db, table_name=table_name)

            # print(query)

        elif exam == "QUIZ2":
            query = str(
                queryfile["HALLTICKET_ALLOCATION"]["QUALIFIER2_STUDENT_CITY_QUERY"]
            ).format(term_code=term_code, db=db, table_name=table_name)
        results = query_bigquery(client, query)

        for index, row in results.iterrows():
            email, f1_city = row["email"], row["f1_city"]
            if email in merged_dict:
                merged_dict[email]["exam_city_codes"].append(f1_city)
            else:
                merged_dict[email] = {
                    "course_codes": [f"{program} QUALIFIER"],
                    "exam_city_codes": [f1_city],
                }

    if (program in ["DS", "ES"]) and exam in ["QUIZ2", "EXAM"]:
        logging.info(
            f"Processing reattempt student city queries for {program} - {exam}"
        )
        if exam == "QUIZ2":
            query = str(
                queryfile["HALLTICKET_ALLOCATION"]["REATTEMPT_STUDENT_CITY_QUERY"]
            ).format(term_code=term_code, db=db, table_name=table_name)
        elif exam == "EXAM":
            query = str(
                queryfile["HALLTICKET_ALLOCATION"]["REATTEMPT2_STUDENT_CITY_QUERY"]
            ).format(term_code=term_code, db=db, table_name=table_name)
        results = query_bigquery(client, query)

        for index, row in results.iterrows():
            email, f1_city = row["email"], row["f1_city"]
            if email in merged_dict:
                merged_dict[email]["exam_city_codes"].append(f1_city)
            else:
                merged_dict[email] = {
                    "course_codes": [f"{program} REATTEMPT"],
                    "exam_city_codes": [f1_city],
                }

    if program == "DAD" and exam == "EXAM":
        logging.info("Processing DAD qualifier student city queries.")
        query = str(
            queryfile["HALLTICKET_ALLOCATION"]["DAD_QUALIFIER_STUDENT_CITY_QUERY"]
        ).format(
            dad_qualifier_term_code=dad_qualifier_term_code,
            db=db,
            table_name=table_name,
        )
        results = query_bigquery(client, query)

        for index, row in results.iterrows():
            email, f1_city = row["email"], row["f1_city"]
            if email in merged_dict:
                merged_dict[email]["exam_city_codes"].append(f1_city)
            else:
                merged_dict[email] = {
                    "course_codes": [f"{program} QUALIFIER"],
                    "exam_city_codes": [f1_city],
                }

    logging.info("Completed processing program data.")
    return merged_dict


def prepare_final_results(merged_dict, program):
    """
    Prepares final structured results from the merged data.
    """
    logging.info("Preparing final results.")
    final_results = []
    for email, data in merged_dict.items():
        if len(data["exam_city_codes"]) > 1:
            data["exam_city_codes"] = [
                data["exam_city_codes"][0]
            ]  # Keep only the first city
        course_codes = ",".join(sorted(set(data["course_codes"])))
        city = ", ".join(data["exam_city_codes"])
        final_results.append(
            {
                "program": program,
                "email": email,
                "course_codes": course_codes,
                "city": city,
            }
        )

    logging.info("Final results prepared successfully.")
    return final_results

def map_ph_friendly(x):
    val = str(x).strip().lower()
    if val.startswith("y"):
        return "YES"
    elif val.startswith("n"):
        return "NO"
    else:
        return "NO"



def clean_tc_details(tc_details):
    """
    Cleans the test center (TC) details DataFrame.
    - Extracts pincode from the last 6 characters of 'TC Address'.
    - Converts 'City' and 'State' to uppercase and standardizes separators.
    - Converts 'PH Friendly (Yes/No)' column to a uniform 'YES' or 'NO'.
    - Calculates the number of centers in each city.
    """
    logging.info("Cleaning test center details...")

    tc_details["pincode"] = tc_details["TC Address"].str[-6:]
    tc_details["City"] = (
        tc_details["City"].str.upper().replace({"-": " ", "_": " "}, regex=True)
    )
    tc_details["State"] = tc_details["State"].str.upper()
    # tc_details["ph_friendly"] = tc_details["PH Friendly (Yes/No)"].apply(
    #     lambda x: "YES" if isinstance(x, str) and x.strip().lower().startswith("y") else "NO"
    # )
    tc_details["ph_friendly"] = tc_details["PH Friendly (Yes/No)"].apply(map_ph_friendly)
    tc_details["center_count"] = tc_details.groupby("City")["City"].transform("count")

    logging.info("Test center details cleaned successfully.")
    return tc_details


def update_city_names(tc_details, city_change, tc_code_zone):
    """
    Updates city names in the test center details DataFrame based on city mapping and TC codes.
    """
    logging.info("Updating city names...")

    # Create a mapping from TCS to POD names
    city_change_dict = city_change.set_index("TCS")["POD"].to_dict()
    tc_details["City"] = tc_details["City"].replace(city_change_dict)

    # Standardize city names for matching
    tc_code_zone["city_pattern"] = tc_code_zone["City"].str.upper()

    # Update city names based on TC code and matching patterns
    for index, row in tc_code_zone.iterrows():
        tc_details.loc[
            (tc_details["TC Code"] == row["tc_code"])
            & (tc_details["City"].str.contains(row["city_pattern"])),
            "City",
        ] = row["new_city_name"]

    logging.info("City names updated successfully.")
    return tc_details


def process_ht_details(
    ht_details,
    profile_details,
    city_change,
    audio_question_subject,
    pen_paper_subject,
    graph_subject,
):
    """
    Processes hall ticket (HT) details.
    - Updates city names based on mapping.
    - Identifies subjects requiring audio, pen-paper mode, and graph sheets.
    - Merges student profile details.
    - Converts pincode to numeric.
    """
    logging.info("Processing hall ticket details...")

    ht_details["City"] = (
        ht_details["City"].str.upper().replace({"-": " ", "_": " "}, regex=True)
    )

    # Replace city names based on the mapping
    city_change_dict = city_change.set_index("TCS")["POD"].to_dict()
    ht_details["City"] = ht_details["City"].replace(city_change_dict)

    # Identify students requiring audio assistance
    ht_details["Audio"] = ht_details["course_code"].apply(
        lambda x: "YES" if any(sub in x for sub in audio_question_subject) else "NO"
    )

    # Identify students taking pen-paper exams
    ht_details["pen_paper"] = ht_details["course_code"].apply(
        lambda x: (
            "YES"
            if isinstance(x, str) and any(sub in x for sub in pen_paper_subject)
            else "NO"
        )
    )

    # Count the number of pen-paper subjects
    ht_details["pen_paper_count"] = ht_details["course_code"].apply(
        lambda x: (
            len(set(str(x).split(",")) & set(pen_paper_subject))
            if isinstance(x, str)
            else 0
        )
    )

    # Identify students requiring graph sheets
    ht_details["graph_sheet"] = ht_details["course_code"].apply(
        lambda x: (
            "YES"
            if isinstance(x, str) and any(sub in x for sub in graph_subject)
            else "NO"
        )
    )

    # Merge with student profile details
    logging.info("Merging hall ticket details with student profiles...")
    profile_columns = [
        "email",
        "RollNumber",
        "name",
        "dob",
        "gender",
        "pwd",
        "pwd_category",
        "photo",
        "signature",
        "Age",
        "pincode",
        "password",
        "Program",
        "Level",
        "Extra time",
        "Scribe",
        "personal_email",
    ]
    ht_details = ht_details.merge(
        profile_details[profile_columns],
        left_on=["Emailid", "Student"],
        right_on=["personal_email", "Program"],
        how="left",
    )

    # Convert pincode to numeric, filling missing values with 1
    ht_details["pincode"] = (
        pd.to_numeric(ht_details["pincode"], errors="coerce").fillna(1).astype(int)
    )

    logging.info("Hall ticket details processed successfully.")
    return ht_details


def calculate_extra_time(ht_details):
    logging.info("Starting extra time calculation.")
    ht_details["city_code"] = None  # Initialize city_code column

    # Assign city_code based on conditions and shift
    for shift_value, start_code in city_code_start.items():
        logging.info(f"Processing shift: {shift_value}")

        # Assign city_code for PWD candidates
        ht_details.loc[
            (ht_details["pwd"].isin(["TRUE", "YES"]))
            & (ht_details["shift"] == shift_value),
            "city_code",
        ] = start_code

        # Assign city_code for candidates aged 50 and above, if not already assigned
        ht_details.loc[
            (ht_details["Age"] >= 50)
            & (ht_details["shift"] == shift_value)
            & (ht_details["city_code"].isna()),
            "city_code",
        ] = (
            start_code + 1
        )

        # Assign city_code for pen-paper mode candidates
        ht_details.loc[
            (ht_details["pen_paper"] == "YES")
            & (ht_details["shift"] == shift_value)
            & (ht_details["city_code"].isna()),
            "city_code",
        ] = (
            start_code + 2
        )

        # Assign city_code for graph sheet candidates
        ht_details.loc[
            (ht_details["graph_sheet"] == "YES")
            & (ht_details["shift"] == shift_value)
            & (ht_details["city_code"].isna()),
            "city_code",
        ] = (
            start_code + 3
        )

    logging.info("Checking for duplicate records.")
    # Identify candidates appearing in multiple shifts
    ht_details["Dual"] = ht_details.duplicated(
        subset=["Emailid", "shift"], keep=False
    ).map({True: "YES", False: "NO"})
    ht_details["MultipleRecords"] = ht_details.duplicated(
        subset=["Emailid"], keep=False
    ).map({True: "YES", False: "NO"})

    # Assign city_code for candidates with duplicate entries in a shift
    for shift_value, start_code in city_code_start.items():
        mask = (
            (ht_details["Dual"] == "YES")
            & (ht_details["shift"] == shift_value)
            & (ht_details["city_code"].isna())
        )
        ht_details.loc[mask, "city_code"] = start_code + 6

    logging.info("Extra time calculation completed.")
    return ht_details


def calculate_course_count(ht_details, course_list):
    logging.info("Starting course count calculation.")

    # Calculate course count if missing or empty
    ht_details.loc[
        ht_details["coursecount"].isna() | (ht_details["coursecount"] == ""),
        "coursecount",
    ] = (
        ht_details["course_code"].fillna("").str.count(",") + 1
    )

    # Split course_code into a list
    ht_details["course_id"] = ht_details["course_code"].fillna("").str.split(",")

    def map_course_to_short_name(course_list, course_id_list):
        short_names = []
        for course in course_id_list:
            short_name = course_list.loc[
                course_list["Course_code"] == course, "Short Name"
            ].values
            short_names.append(short_name[0] if len(short_name) > 0 else course)
        return ", ".join(short_names)

    logging.info("Mapping course codes to short names.")
    ht_details["course_id"] = ht_details["course_id"].apply(
        lambda x: (
            map_course_to_short_name(course_list, x) if isinstance(x, list) else ""
        )
    )

    # Append course level information
    ht_details["course_id"] = ht_details.apply(
        lambda x: (
            f'{x["course_id"]} - ({str(x["Level"])} Level)'
            if pd.notna(x["course_id"]) and x["course_id"]
            else ""
        ),
        axis=1,
    )

    logging.info("Course count calculation completed.")
    return ht_details


def allocate_test_centers(ht_details, tc_details, notallocated):
    if "TC Code" not in ht_details.columns:
        ht_details["TC Code"] = None

    # Sort candidates based on priority (PWD, Dual, Multiple Records, Age)
    ht_details = ht_details.sort_values(
        by=["pwd", "Dual", "MultipleRecords", "Age"],
        ascending=[False, False, False, False],
    )

    for email, candidate in ht_details.set_index("email").iterrows():
        # logging.info(f"Processing candidate: {email}")
        if pd.isna(candidate["TC Code"]) or candidate["TC Code"] == "":
            node_count = f"node_count_{candidate['shift'].lower()}"

            # Calculate allocated counts per test center and shift
            allocated_counts = (
                ht_details.groupby(["TC Code", "shift"])
                .size()
                .reset_index(name="allocated_count")
            )

            city = candidate["City"]

            # Filter available test centers based on PWD status and city
            if candidate["pwd"] == "YES":
                logging.info("Candidate is PWD. Prioritizing PWD-friendly centers.")
                available_centers = tc_details[
                    (tc_details[node_count] > 0)
                    & (tc_details["City"] == city)
                    & (tc_details["ph_friendly"] == "YES")
                ].copy()
                if available_centers.empty:
                    logging.info(
                        "No PWD-friendly centers available. Considering other centers in the city."
                    )
                    available_centers = tc_details[
                        (tc_details[node_count] > 0) & (tc_details["City"] == city)
                    ].copy()
            else:
                available_centers = tc_details[
                    (tc_details[node_count] > 0) & (tc_details["City"] == city)
                ].copy()

            # Expand search if no centers are found
            if available_centers.empty and notallocated == 2:
                logging.info("No centers found in exact city. Expanding search.")
                # city_name_parts = city.split()

                city = str(city).strip() if pd.notnull(city) else ""
                city_name_parts = city.split()

                if city_name_parts:
                    search_term = (
                        " ".join(city_name_parts[:-1])
                        if len(city_name_parts) > 1
                        else city_name_parts[0]
                    )
                    available_centers = tc_details[
                        (tc_details[node_count] > 0)
                        & (
                            tc_details["City"].str.contains(
                                search_term, case=False, na=False
                            )
                        )
                    ].copy()
                else:
                    search_term = ""

            # Merge allocated count data
            available_centers = available_centers.merge(
                allocated_counts, how="left", left_on=["TC Code"], right_on=["TC Code"]
            )

            # Calculate remaining capacity
            available_centers["allocated_count"] = available_centers[
                "allocated_count"
            ].fillna(0)
            available_centers["remaining_capacity"] = (
                available_centers[node_count] - available_centers["allocated_count"]
            )
            available_centers = available_centers[
                available_centers["remaining_capacity"] > 0
            ].copy()

            # Calculate distance based on pincode
            available_centers["pincode"] = (
                pd.to_numeric(available_centers["pincode"], errors="coerce")
                .fillna(1)
                .astype(int)
            )
            candidate_pincode = int(candidate["pincode"])
            available_centers["distance"] = np.abs(
                available_centers["pincode"] - candidate_pincode
            )

            # Sort by distance to find the nearest center
            available_centers = available_centers.sort_values("distance")
            nearest_center = (
                available_centers.iloc[0] if not available_centers.empty else None
            )

            # Assign test center details to candidate
            if nearest_center is not None:
                # logging.info(f"Allocating test center {nearest_center['TC Code']} to candidate {email}.")
                ht_details.loc[ht_details["email"] == email, "TC Code"] = (
                    nearest_center["TC Code"]
                )
                ht_details.loc[ht_details["email"] == email, "PH Friendly (Yes/No)"] = (
                    nearest_center["PH Friendly (Yes/No)"]
                )
                ht_details.loc[ht_details["email"] == email, "State"] = nearest_center[
                    "State"
                ]

            else:
                logging.info(f"No suitable test center found for candidate {email}.")

    logging.info("Test center allocation completed.")
    return ht_details


def allocate_city_code(ht_details, tc_details, city_code_start):
    if "city_code" not in ht_details.columns:
        ht_details["city_code"] = np.nan  # Use NaN instead of None

    # Ensure "Serial Number" exists in tc_details
    if "Serial Number" not in tc_details.columns:
        raise ValueError("tc_details must contain a 'Serial Number' column")

    # Assign city codes based on shift and serial number (row-wise string concatenation)
    mask = ht_details["city_code"].isna() | (ht_details["city_code"] == "")
    serials = tc_details["Serial Number"].astype(str)
    # If city_code is empty, assign shift+serial; else, append serial to existing city_code
    for idx in ht_details[mask].index:
        current_code = ht_details.at[idx, "city_code"]
        serial = serials.iloc[idx] if idx < len(serials) else ""
        if not current_code or pd.isna(current_code) or current_code == "nan":
            mapped = str(city_code_start.get(ht_details.at[idx, "shift"], ""))
            ht_details.at[idx, "city_code"] = mapped + serial
        else:
            ht_details.at[idx, "city_code"] = str(current_code) + serial

    return ht_details

def allocate_city_code(ht_details, tc_details, city_code_start):
    if "city_code" not in ht_details.columns:
        ht_details["city_code"] = np.nan  # Use NaN instead of None
    
    # Ensure "Serial Number" exists in tc_details
    if "Serial Number" not in tc_details.columns:
        raise ValueError("tc_details must contain a 'Serial Number' column")

    # Assign city codes based on shift and serial number
    ht_details.loc[
        ht_details["city_code"].isna(), 
        "city_code"
    ] = ht_details["shift"].map(city_code_start) + str(tc_details["Serial Number"].values)


    return ht_details
def save_data(ht_details, output_file: str):
    """Saves the given DataFrame to a CSV file."""
    logging.info(f"Saving data to {output_file}")
    ht_details.to_csv(output_file, index=False)
    logging.info("Data saved successfully")


def preprocess_profile_details(profile_details):
    """Preprocesses profile details by ensuring the pincode is numeric."""
    logging.info("Preprocessing profile details")
    profile_details["pincode"] = profile_details["pincode"].apply(
        lambda x: 1 if not str(x).isdigit() else int(x)
    )
    logging.info("Preprocessing complete")
    return profile_details


def profile():
    """Fetches and processes profile details from BigQuery."""
    profile_details = []
    unique_entries = set()
    for program in programs:
        logging.info(f"Processing program: {program}")
        client = init_bigquery_client(program)
        db = "PRODUCTION_DS_WAREHOUSE" if program == "DS" else "PRODUCTION_DATABASE"
        table_name = (
            "DiplomaJoiningApplication" if program == "DAD" else "JoiningApplication"
        )

        logging.info("Starting BigQuery execution")
        query = str(queryfile["HALLTICKET_ALLOCATION"]["PROFILE_DATA_QUERY"]).format(
            db=db,
            program=program,
            table_name=table_name,
            exam_date=exam_date,
            term_code=term_code,
            dad_qualifier_term_code=dad_qualifier_term_code,
        )
        results = query_bigquery(client, query)
        logging.info("BigQuery execution completed")

        df = pd.DataFrame(results)
        logging.info(f"Fetched {len(df)} records for program {program}")

        # Remove duplicates based on Program and personal_email
        df = df.drop_duplicates(subset=["Program", "personal_email"], keep="first")
        logging.info(f"After duplicate removal: {len(df)} records")

        # Remove entries that already exist in unique_entries
        df = df[
            ~df.apply(
                lambda x: (x["Program"], x["personal_email"]) in unique_entries, axis=1
            )
        ]
        unique_entries.update(zip(df["Program"], df["personal_email"]))

        logging.info(f"Final record count for program {program}: {len(df)}")
        profile_details.append(df)

    if profile_details:
        merged_df = pd.concat(profile_details, ignore_index=True)
        profile_details_csv_filename = "CSV/profile_details.csv"
        logging.info(f"Saving merged profile details to {profile_details_csv_filename}")
        merged_df.to_csv(profile_details_csv_filename, index=False)
        logging.info("Profile details saved successfully")


def main():
    logging.info("Script Execution Started")
    final_results = profile_details = []

    # Check if exam is QUIZ1 or QUIZ2 and process accordingly
    if exam in ["QUIZ1", "QUIZ2"]:
        for program in programs:
            logging.info(f"Processing program: {program}")
            client = init_bigquery_client(program)
            db = "PRODUCTION_DS_WAREHOUSE" if program == "DS" else "PRODUCTION_DATABASE"
            table_name = (
                "DiplomaJoiningApplication"
                if program == "DAD"
                else "JoiningApplication"
            )

            # Process program data and prepare final results
            merged_dict = process_program_data(
                program,
                client,
                db,
                term_code,
                exam,
                dad_qualifier_term_code,
                queryfile,
                table_name,
            )
            program_results = prepare_final_results(merged_dict, program)
            final_results.extend(program_results)

        # Convert to DataFrame and clean city names
        final_df = pd.DataFrame(final_results)
        final_df["city"] = (
            final_df["city"].str.upper().replace({"-": " ", "_": " "}, regex=True)
        )

        final_df["shift"] = shift[0]
        final_df["coursecount"] = final_df["course_codes"].apply(
            lambda x: len(x.split(",")) if pd.notna(x) else 0
        )
        final_df.to_csv("CSV/final_results.csv", index=False)

    # exit
    # Load final results from CSV
    final_df = pd.read_csv("CSV/final_results.csv")
    final_df["city"] = (
        final_df["city"].str.upper().replace({"-": " ", "_": " "}, regex=True)
    )

    # Create pivot table for city-wise distribution
    citywise_pivot = final_df.pivot_table(
        index=["city", "shift"], values="email", aggfunc="count", fill_value=0
    )
    citywise_pivot.to_csv("CSV/citywise_pivot.csv")

    logging.info("Running qp_mapping script")
    subprocess.run(["python", "qp_mapping.py"], check=True)
    logging.info("qp_mapping completed")
    
    
    # global tc_details
    # tc_details["Serial Number"] = range(11, len(tc_details) + 11)
    # tc_details = clean_tc_details(tc_details)
    # tc_details = update_city_names(tc_details, city_change, tc_code_zone)
    # logging.info("Loading profile details")
    
    profile()
    profile_details = pd.read_csv("CSV/profile_details.csv")
    profile_details = preprocess_profile_details(profile_details)
    logging.info("Profile processing completed")

    # Load and process hall ticket details
    logging.info("Processing hall ticket details")
    ht_details = pd.read_csv("CSV/dual_handle_ht_data.csv")

    ht_details = process_ht_details(
        ht_details,
        profile_details,
        city_change,
        audio_question_subject,
        pen_paper_subject,
        graph_subject,
    )
    ht_details = calculate_extra_time(ht_details)
    ht_details = calculate_course_count(ht_details, course_list)

    # Allocate test centers
    logging.info("Allocating test centers")
    ht_details = allocate_test_centers(ht_details, tc_details, 1)
    ht_details = allocate_test_centers(ht_details, tc_details, 2)

    # ht_details = allocate_city_code(ht_details, tc_details, city_code_start)
    logging.info("Test center allocation completed")

    # # Replace empty city_code values with default "YTC"
    ht_details["city_code"] = ht_details["city_code"].replace("", "YTC")
    save_data(tc_details, "CSV/updated_tc_details.csv")
    save_data(ht_details, "CSV/updated_ht_details.csv")

    logging.info("Running PODShufflingLogic script")
    subprocess.run(["python", "PODShufflingLogic.py"], check=True)
    totcs = pd.read_csv("CSV/updated_ht_details_with_shuffling.csv")
    logging.info("POD shuffling completed")

    # Generate unique sorting fields
    logging.info("Generating sorting fields")
    sorting_value = totcs["city_code"].astype(str) + totcs["serial_no"].astype(
        str
    ).str.zfill(5)
    totcs["sorting field"] = sorting_value
    totcs["unique_id"] = sorting_value
    totcs["seating_number"] = sorting_value

    # Modify email IDs and hall ticket information
    logging.info("Modifying email and hall ticket details")
    totcs["Emailid"] = totcs.apply(
        lambda row: row["Emailid"] if row["email"] == "" else row["email"], axis=1
    )
    totcs["exam_type"] = "ONLINE"
    totcs["exam_session"] = totcs["shift"]
    totcs["shift"] = totcs["shift"].apply(lambda x: "S2" if x == "AN" else "S1")
    totcs["courseid"] = totcs["course_id"]
    totcs["TC_Code"] = totcs["TC Code"]
    # totcs["State"] = ""#totcs['TC Code']
    totcs["Course code"] = totcs["course_code"]
    totcs["HallTicket Template"] = totcs["HallTicket Template Name"]
    totcs["exam_date"] = exam_date
    totcs["HT Link"] = totcs["application_number"] = ""
    totcs["Hall ticket Name"] = totcs["RollNumber"] + ".pdf"

    columns_to_keep = [
        "seating_number",
        "unique_id",
        "Emailid",
        "name",
        "dob",
        "courseid",
        "coursename",
        "Subject Name",
        "exam_type",
        "exam_date",
        "exam_session",
        "TC_Code",
        "City",
        "State",
        "gender",
        "pwd",
        "Extra time",
        "pwd_category",
        "Scribe",
        "coursecount",
        "city_code",
        "RollNumber",
        "sorting field",
        "password",
        "application_number",
        "photo",
        "signature",
        "shift",
        "HallTicket Template",
        "Audio",
        "Hall ticket Name",
        "Student",
        "Age",
        "HT Link",
        "pen_paper",
        "pen_paper_count",
        "graph_sheet",
        "Dual",
        "Course code",
        "email",
        "personal_email",
    ]
    totcs_filtered = totcs[columns_to_keep]
    # Modify specific columns based on conditions
    logging.info("Processing dual status modifications")
    columns_to_modify = [
        "Emailid",
        "photo",
        "signature",
        "RollNumber",
        "Hall ticket Name",
        "Dual",
    ]
    record_count = {col: {} for col in columns_to_modify}

    for column in columns_to_modify:

        def modify_value(row):
            value = row[column]
            dual_status = row["Dual"]
            count = record_count[column].get(value, 0) + 1
            record_count[column][value] = count

            if column in ["RollNumber", "Hall ticket Name"] and dual_status == "YES":
                prefix = {2: "D_", 3: "DD_", 4: "DDD_"}.get(
                    count, "DDD_" if count >= 4 else ""
                )
                return f"{prefix}{value}"
            elif column in ["photo", "signature"] and dual_status == "YES":
                return f"{count - 1}_{value}" if count > 1 else value
            else:
                return value

        totcs_filtered[column] = totcs_filtered.apply(modify_value, axis=1)

    totcs_filtered.to_csv("CSV/processed_data.csv", index=False)
    logging.info("Script Execution Completed")


if __name__ == "__main__":
    main()
