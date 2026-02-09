import logging
from google.cloud import bigquery
import pandas as pd
import sys
import yaml
import numpy as np
import os
import subprocess

# Configure logging
log_file = "execution_log.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)],
)


# Define exam parameters
QUALIFIER_PRECEDCTION = 0
programs = ["ES","DAD","DS"]  # List of programs
shift =  ["AN"]  # ["AN"]  #Exam shifts
city_code_start = {
    "S1": 100, "S2": 300
}  # {"S1": 100, "S2": 300}  # Starting city codes for shifts
exam = "QUIZ2"
term_code = "F3-2025"  # Term code
dad_qualifier_term_code = "F3-2025"  # DAD qualifier term code
exam_date = "2025-11-23"  # Exam date
pen_paper_subject = ['CS4001','MA2001','CS4003','MA3012','MA2101','EE2102','EE3101','EE3103','EE3104','EE3106', 'EE4102']
graph_subject = []
audio_question_subject = []
# Applicable courses

applicable_course_in_exam = ['CS1001','HS1001','MA1001','MA1002','HS1002','MA1003','MA1004','CS2001','CS2002','CS2003','CS2004','MS2001','MS2002','CS2005','CS2006','CS2007','DA2001','CS3002','CS3001','CS3004','CS3003','GN3001','DA5006','DA5004','MS4002','MS4023','CS3031','DA5013','DA5002','DA5003','CS4001','MS4001','MA2001','CS4022','DA5007','MS3034','CS4003','MA3012','CS4024','DA4001','CS4010','HS1101','EE1101','MA1101','HS1102','EE1102','EE1103','CS2101','MA2101','EE2101','EE2102','EE3101','EE2103','EE3102','EE3103','EE4104','EE3104','EE4102','GN3001','EE4101','EE4108','EE3106']
applicable_course_in_exam_str = ", ".join([f"'{course}'" for course in applicable_course_in_exam])

# Course registration types
applicable_course_registration_type_in_exam = ["REPEAT_FULL_COURSE", "NEW_COURSE", "IMPROVEMENT"]
applicable_course_registration_type_in_exam_str = ", ".join([f"'{course}'" for course in applicable_course_registration_type_in_exam])
# Load QP details
qp_details_file = "CSV/qp_details.csv"
qp_details = pd.read_csv(qp_details_file)
qp_details.columns = [col.strip() for col in qp_details.columns]  # Clean column names


# Validate expected columns
required_columns = ["shift", "course_code", "course_count", "coursename", "HallTicket Template Name"]
missing_cols = [col for col in required_columns if col not in qp_details.columns]
if missing_cols:
    logging.error(f"Missing columns in qp_details.csv: {missing_cols}")
    print(f"❌ Error: Missing columns in qp_details.csv: {missing_cols}")
    sys.exit(1)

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

special_exception_list = pd.read_csv(
    "https://docs.google.com/spreadsheets/d/e/2PACX-1vQJnDcOoSnpZY-Yfvw49Mnl8FYEfqlym8PqXJk751h9cuVSiPXbdbwLzv1hnWH39MeuLVgBR0jDnNhK/pub?gid=342422040&single=true&output=csv"
)
# Load and process test center details
logging.info("Loading test center details")

global tc_details
tc_details = pd.read_csv(
    "CSV/TCS_details.csv"
)
# Clean columns
tc_details.columns = tc_details.columns.str.strip()

# Rename for consistency
tc_details.rename(columns={"TC Code": "tc_code","State": "state","City": "city","TC Code": "tc_code"}, inplace=True)


# Load query file
try:
    queryfile = yaml.safe_load(open("C:/ksams/AllConfig/Query/query.yaml"))
    logging.info("Successfully loaded query.yaml.")
except Exception as e:
    logging.error(f"Error loading query.yaml: {e}")
    sys.exit(1)

def init_bigquery_client(program):
    try:
        key_path = f"C:/ksams/AllConfig/Bigquery/{program}_BIGQUERY.json"
        return bigquery.Client.from_service_account_json(key_path)
    except Exception as e:
        logging.error(f"BigQuery init failed for {program}: {e}")
        return None

def query_bigquery(client, query):
    # print(query)
    try:
        job = client.query(query)
        result = job.result()
        return pd.DataFrame([dict(row) for row in result]) if result.total_rows > 0 else pd.DataFrame()
    except Exception as e:
        logging.error(f"Query failed: {e}\n{query}")
        return pd.DataFrame()

def merge_results(course_dict, city_dict):
    return {
        email: {
            "course_codes": course_dict.get(email, []),
            "exam_city_codes": city_dict.get(email, [])
        } for email in course_dict
    }

def prepare_final_results(merged_dict, program):
    final = []
    for email, data in merged_dict.items():
        city = data["exam_city_codes"][0] if data["exam_city_codes"] else ""
        final.append({
            "program": program,
            "email": email,
            "course_codes": ",".join(sorted(set(data["course_codes"]))),
            "city": city
        })
    return final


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
        df = df.drop_duplicates(subset=["program", "personal_email"], keep="first")
        logging.info(f"After duplicate removal: {len(df)} records")

        # Remove entries that already exist in unique_entries
        df = df[
            ~df.apply(
                lambda x: (x["program"], x["personal_email"]) in unique_entries, axis=1
            )
        ]
        unique_entries.update(zip(df["program"], df["personal_email"]))

        logging.info(f"Final record count for program {program}: {len(df)}")
        profile_details.append(df)

    if profile_details:
        merged_df = pd.concat(profile_details, ignore_index=True)
        profile_details_csv_filename = "CSV/profile_details.csv"
        logging.info(f"Saving merged profile details to {profile_details_csv_filename}")
        merged_df.to_csv(profile_details_csv_filename, index=False)
        logging.info("Profile details saved successfully")
        
def preprocess_profile_details(profile_details):
    """Preprocesses profile details by ensuring the pincode is numeric."""
    logging.info("Preprocessing profile details")
    profile_details["pincode"] = profile_details["pincode"].apply(
        lambda x: 1 if not str(x).isdigit() else int(x)
    )
    logging.info("Preprocessing complete")
    return profile_details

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
    
    ht_details["exam_type"] = "ONLINE" 
    ht_details["exam_session"] = ht_details["shift"] 
    ht_details["hallticket_template_name"] = ht_details["hallticket_template_name"] 
    ht_details["shift"] = ht_details["shift"].apply(lambda x: "S2" if x == "AN" else "S1")
    ht_details["exam_date"] = exam_date
    ht_details["tc_code"]=ht_details["ht_link"] = ht_details["application_number"] = ""
    
    
    

    ht_details["city"] = (
        ht_details["city"].str.upper().replace({"-": " ", "_": " "}, regex=True)
    )

    # Replace city names based on the mapping
    city_change_dict = city_change.set_index("TCS")["POD"].to_dict()
    ht_details["city"] = ht_details["city"].replace(city_change_dict)

    # Identify students requiring audio assistance
    ht_details["audio"] = ht_details["course_code"].apply(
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
        "roll_number",
        "name",
        "dob",
        "gender",
        "pwd",
        "pwd_category",
        "photo",
        "signature",
        "age",
        "pincode",
        "password",
        "program",
        "level",
        "extra_time",
        "scribe",
        "personal_email",
    ]
    ht_details = ht_details.merge(
        profile_details[profile_columns],
        left_on=["emailid", "student"],
        right_on=["personal_email", "program"],
        how="left",
    )
    
    # Convert pincode to numeric, filling missing values with 1
    ht_details["pincode"] = (
        pd.to_numeric(ht_details["pincode"], errors="coerce").fillna(1).astype(int)
    )
    ht_details["hall_ticket_name"] = ht_details["roll_number"] + ".pdf"
    exception_emails = special_exception_list.query(f"exam == '{exam}'")["email"].str.lower().unique()
    ht_details["special_exception"] = ht_details["email"].str.lower().isin(exception_emails).map({True: "YES", False: "NO"})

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
            (ht_details["age"] >= 50)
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
    ht_details["dual"] = ht_details.duplicated(
        subset=["emailid", "shift"], keep=False
    ).map({True: "YES", False: "NO"})
    ht_details["MultipleRecords"] = ht_details.duplicated(
        subset=["emailid"], keep=False
    ).map({True: "YES", False: "NO"})

    # Assign city_code for candidates with duplicate entries in a shift
    for shift_value, start_code in city_code_start.items():
        mask = (
            (ht_details["dual"] == "YES")
            & (ht_details["shift"] == shift_value)
            & (ht_details["city_code"].isna())
        )
        ht_details.loc[mask, "city_code"] = start_code + 6

    logging.info("Extra time calculation completed.")
    return ht_details


def calculate_course_count(ht_details, course_list):
    logging.info("Starting course count calculation.")
    # print(ht_details.columns)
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
            f'{x["course_id"]} '
            if pd.notna(x["course_id"]) and x["course_id"]
            else ""
        ),
        axis=1,
    )

    logging.info("Course count calculation completed.")
    return ht_details

def allocate_test_centers(ht_details, tc_details, notallocated, special_exception_list, exam, city_code_start=None):
    """
    Allocate test centers to candidates with handling for:
    - Special exceptions
    - PWD candidates (PH friendly centers)
    - MultipleRecords (same center across all shifts)
    - Normal allocation with city/pincode proximity
    - Female-only centers (tc_code = 39996)
    """

    # Default city_code_start if not passed
    if city_code_start is None:
        city_code_start = {"S1": 100, "S2": 300}

    if "tc_code" not in ht_details.columns:
        ht_details["tc_code"] = None

    # Sort by allocation priority
    ht_details = ht_details.sort_values(
        by=["special_exception", "pwd", "dual", "MultipleRecords", "age", "gender"],
        ascending=[False, False, False, False, False, True],
    )

    # Special exception mapping
    special_map = (
        special_exception_list.query(f"exam == '{exam}'")[["email", "tc_code", "city"]]
        .dropna(subset=["email", "tc_code"])
        .drop_duplicates(subset=["email"], keep="first")
        .copy()
    )
    special_map["email"] = special_map["email"].str.lower()
    special_map = special_map.set_index("email").to_dict("index")

    # Iterate through candidates
    for email, candidate in ht_details.set_index("email").iterrows():
        email_lower = str(email).lower() if pd.notna(email) else ""

        # --- Special exception allocation ---
        if candidate.get("special_exception") == "YES" and email_lower in special_map:
            se_entry = special_map[email_lower]
            se_tc_code = str(se_entry.get("tc_code")).strip()

            if se_tc_code != "IBA":
                nearest_center = tc_details[tc_details["tc_code"].astype(str) == se_tc_code]
                if not nearest_center.empty:
                    nearest_center = nearest_center.iloc[0]
                    city_code = candidate.get("city_code", "")

                    if pd.isna(city_code) or str(city_code).strip() == "":
                        ht_details.loc[ht_details["email"] == email, [
                            "tc_code", "PH Friendly (Yes/No)", "state", "city_code"
                        ]] = [
                            nearest_center["tc_code"],
                            nearest_center.get("PH Friendly (Yes/No)", "NO"),
                            nearest_center["state"],
                            nearest_center["serial_number"] + city_code_start[candidate["shift"].upper()]
                        ]
                    else:
                        ht_details.loc[ht_details["email"] == email, [
                            "tc_code", "PH Friendly (Yes/No)", "state"
                        ]] = [
                            nearest_center["tc_code"],
                            nearest_center.get("PH Friendly (Yes/No)", "NO"),
                            nearest_center["state"]
                        ]
                continue

            elif se_tc_code == "IBA":
                ht_details.loc[ht_details["email"] == email, [
                    "tc_code", "PH Friendly (Yes/No)", "state"
                ]] = ["IBA", "YES", "IBA"]
                continue
            
            
            
        
        # --- MultipleRecords handling ---
        if candidate.get("MultipleRecords") == "YES":
            candidate_shifts = (
                ht_details.loc[ht_details["email"] == email, "shift"]
                .dropna().str.lower().unique()
            )

            available_centers = tc_details.copy()
            for shift in candidate_shifts:
                node_col = f"node_count_{shift}"

                # allocated counts for this shift
                allocated_counts = (
                    ht_details.groupby(["tc_code", "shift"]).size().reset_index(name="allocated_count")
                )
                allocated_counts["tc_code"] = allocated_counts["tc_code"].astype(str)

                available_centers["tc_code"] = available_centers["tc_code"].astype(str)
                available_centers = available_centers.merge(
                    allocated_counts[allocated_counts["shift"] == shift],
                    how="left", on="tc_code"
                ).rename(columns={"allocated_count": f"allocated_{shift}"})

                available_centers[f"allocated_{shift}"] = available_centers[f"allocated_{shift}"].fillna(0)
                available_centers[f"remaining_{shift}"] = (
                    available_centers[node_col] - available_centers[f"allocated_{shift}"]
                )
                available_centers = available_centers[available_centers[f"remaining_{shift}"] > 0]

            # pick nearest center
            if not available_centers.empty:
                candidate_pincode = int(candidate["pincode"])
                available_centers["pincode"] = pd.to_numeric(
                    available_centers["pincode"], errors="coerce"
                ).fillna(1).astype(int)
                available_centers["distance"] = np.abs(available_centers["pincode"] - candidate_pincode)
                nearest_center = available_centers.sort_values("distance").iloc[0]

                # Female-only rule
                if str(nearest_center["tc_code"]) == "39996" and candidate["gender"].upper() != "FEMALE" and candidate["city"].upper()=="CHENNAI":
                    logging.info(f"Skipping TC 39996 for {email} (not female).")
                else:
                    for shift in candidate_shifts:
                        city_code = candidate.get("city_code", "")
                        mask = (ht_details["email"] == email) & (ht_details["shift"].str.lower() == shift)

                        if pd.isna(city_code) or str(city_code).strip() == "":
                            ht_details.loc[mask, ["tc_code", "PH Friendly (Yes/No)", "state", "city_code"]] = [
                                nearest_center["tc_code"],
                                nearest_center.get("PH Friendly (Yes/No)", "NO"),
                                nearest_center["state"],
                                nearest_center["serial_number"] + city_code_start[shift.upper()]
                            ]
                        else:
                            ht_details.loc[mask, ["tc_code", "PH Friendly (Yes/No)", "state"]] = [
                                nearest_center["tc_code"],
                                nearest_center.get("PH Friendly (Yes/No)", "NO"),
                                nearest_center["state"]
                            ]

                    # reduce node count for all shifts
                    for shift in candidate_shifts:
                        node_col = f"node_count_{shift}"
                        tc_details.loc[tc_details["tc_code"] == nearest_center["tc_code"], node_col] -= 1

                continue  # skip normal allocation

        # --- Normal allocation ---
        if pd.isna(candidate["tc_code"]) or candidate["tc_code"] == "":
            node_count = f"node_count_{candidate['shift'].lower()}"

            # allocated counts
            allocated_counts = (
                ht_details.groupby(["tc_code", "shift"]).size().reset_index(name="allocated_count")
            )
            allocated_counts["tc_code"] = allocated_counts["tc_code"].astype(str)

            city = candidate["city"]

            if candidate["pwd"] == "YES":
                available_centers = tc_details[
                    (tc_details[node_count] > 0) & (tc_details["city"] == city) & (tc_details["ph_friendly"] == "YES")
                ].copy()
                if available_centers.empty:
                    available_centers = tc_details[(tc_details[node_count] > 0) & (tc_details["city"] == city)].copy()
            else:
                available_centers = tc_details[(tc_details[node_count] > 0) & (tc_details["city"] == city)].copy()

            if available_centers.empty and notallocated == 2:
                city = str(city).strip() if pd.notnull(city) else ""
                city_name_parts = city.split()
                if city_name_parts:
                    search_term = " ".join(city_name_parts[:-1]) if len(city_name_parts) > 1 else city_name_parts[0]
                    available_centers = tc_details[
                        (tc_details[node_count] > 0) & (tc_details["city"].str.contains(search_term, case=False, na=False))
                    ].copy()

            available_centers["tc_code"] = available_centers["tc_code"].astype(str)
            available_centers = available_centers.merge(
                allocated_counts, how="left", left_on=["tc_code"], right_on=["tc_code"]
            )

            available_centers["allocated_count"] = available_centers["allocated_count"].fillna(0)
            available_centers["remaining_capacity"] = available_centers[node_count] - available_centers["allocated_count"]
            available_centers = available_centers[available_centers["remaining_capacity"] > 0].copy()

            if not available_centers.empty:
                candidate_pincode = int(candidate["pincode"])
                available_centers["pincode"] = pd.to_numeric(
                    available_centers["pincode"], errors="coerce"
                ).fillna(1).astype(int)
                available_centers["distance"] = np.abs(available_centers["pincode"] - candidate_pincode)
                nearest_center = available_centers.sort_values("distance").iloc[0]

                # Female-only rule
                if str(nearest_center["tc_code"]) == "39996" and candidate["gender"].upper() != "FEMALE"  and candidate["city"].upper()=="CHENNAI":
                    logging.info(f"Skipping TC 39996 for {email} (not female).")
                    continue

                city_code = candidate.get("city_code", "")
                if pd.isna(city_code) or str(city_code).strip() == "":
                    ht_details.loc[ht_details["email"] == email, [
                        "tc_code", "PH Friendly (Yes/No)", "state", "city_code"
                    ]] = [
                        nearest_center["tc_code"],
                        nearest_center.get("PH Friendly (Yes/No)", "NO"),
                        nearest_center["state"],
                        nearest_center["serial_number"] + city_code_start[candidate['shift'].upper()]
                    ]
                else:
                    ht_details.loc[ht_details["email"] == email, [
                        "tc_code", "PH Friendly (Yes/No)", "state"
                    ]] = [
                        nearest_center["tc_code"],
                        nearest_center.get("PH Friendly (Yes/No)", "NO"),
                        nearest_center["state"]
                    ]
            else:
                logging.info(f"No suitable center found for {email} ({notallocated})")

    logging.info("Test center allocation completed.")
    return ht_details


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
    tc_details["city"] = (
        tc_details["city"].str.upper().replace({"-": " ", "_": " "}, regex=True)
    )
    tc_details["state"] = tc_details["state"].str.upper()

    tc_details["ph_friendly"] = tc_details["PH Friendly (Yes/No)"].apply(map_ph_friendly)
    tc_details["center_count"] = tc_details.groupby("city")["city"].transform("count")

    logging.info("Test center details cleaned successfully.")
    return tc_details


def update_city_names(tc_details, city_change, tc_code_zone):
    """
    Updates city names in the test center details DataFrame based on city mapping and TC codes.
    """
    logging.info("Updating city names...")

    # Create a mapping from TCS to POD names
    city_change_dict = city_change.set_index("TCS")["POD"].to_dict()
    tc_details["city"] = tc_details["city"].replace(city_change_dict)

    # Standardize city names for matching
    tc_code_zone["city_pattern"] = tc_code_zone["city"].str.upper()

    # Update city names based on TC code and matching patterns
    for index, row in tc_code_zone.iterrows():
        tc_details.loc[
            (tc_details["tc_code"] == row["tc_code"])
            & (tc_details["city"].str.contains(row["city_pattern"])),
            "city",
        ] = row["new_city_name"]

    logging.info("City names updated successfully.")
    return tc_details


    
def main():
    final_results = []
    for program in programs:
        client = init_bigquery_client(program)
        db = "PRODUCTION_DS_WAREHOUSE" if program == "DS" else "PRODUCTION_DATABASE"
        table = "DiplomaJoiningApplication" if program == "DAD" else "JoiningApplication"
        merged = process_program_data(program, client, db, term_code, exam, dad_qualifier_term_code, queryfile, table)
        final_results.extend(prepare_final_results(merged, program))

    df = pd.DataFrame(final_results)
    df["city"] = df["city"].str.upper().str.replace("-", " ").str.replace("_", " ")
    df["shift"] = shift[0]
    df["coursecount"] = df["course_codes"].apply(lambda x: len(x.split(",")) if pd.notna(x) else 0)
    df.to_csv("CSV/final_results.csv", index=False)
    
    logging.info("Running qp_mapping script")
    subprocess.run(["python", "qp_mapping_sqlite.py"], check=True)
    logging.info("qp_mapping completed")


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
    columns_to_keep = [
    "seating_number", "unique_id", "email", "name", "dob", "course_id", "course_name",
    "subject_name", "exam_type", "exam_date", "exam_session", "tc_code", "city", "state",
    "gender", "pwd", "extra_time", "pwd_category", "scribe", "coursecount", "city_code",
    "roll_number", "sorting_field", "password", "application_number", "photo", "signature",
    "shift", "hallticket_template_name", "audio", "hall_ticket_name", "student", "age", "ht_link",
    "pen_paper", "pen_paper_count", "graph_sheet", "dual", "course_code", "emailid",
    "personal_email", "pincode","special_exception","level"
]

    # Add missing columns with None
    for col in columns_to_keep:
        if col not in ht_details.columns:
            ht_details[col] = None
    
    # Reorder columns
    ht_details = ht_details[columns_to_keep]
    
    # Export to CSV
    
    ht_details = calculate_extra_time(ht_details)
    ht_details = calculate_course_count(ht_details, course_list)
    ht_details.to_csv("updated_ht_details.csv", index=False)
    print("CSV exported as 'updated_ht_details.csv'")
    
    
    global tc_details
    tc_details["serial_number"] = range(11, len(tc_details) + 11)
    tc_details = clean_tc_details(tc_details)
    tc_details = update_city_names(tc_details, city_change, tc_code_zone)
    
    
    # logging.info("Allocating test centers")
    ht_details = allocate_test_centers(ht_details, tc_details, 1,special_exception_list,exam)
    ht_details = allocate_test_centers(ht_details, tc_details, 2,special_exception_list,exam)
    # logging.info("Test center allocation completed")
    ht_details["tc_code"] = ht_details["tc_code"].replace("", "YTC")
    ht_details["city_code"] = ht_details["city_code"].replace("", "308")
    
    
    ht_details.to_csv("CSV/updated_ht_details.csv", index=False)
    tc_details.to_csv("CSV/updated_tc_details.csv", index=False)
    print("CSV exported as 'updated_ht_details.csv'")
    
    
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
    
    
    logging.info("Processing dual status modifications")
    columns_to_modify = [
        "email",
        "photo",
        "signature",
        "roll_number",
        "hall_ticket_name",
        "dual",
    ]
    record_count = {col: {} for col in columns_to_modify}

    for column in columns_to_modify:

        def modify_value(row):
            value = row[column]
            dual_status = row["dual"]
            count = record_count[column].get(value, 0) + 1
            record_count[column][value] = count

            if column in ["roll_number", "hall_ticket_name"] and dual_status == "YES":
                prefix = {2: "D_", 3: "DD_", 4: "DDD_"}.get(
                    count, "DDD_" if count >= 4 else ""
                )
                return f"{prefix}{value}"
            elif column in ["photo", "signature","email"] and dual_status == "YES":
                return f"{count - 1}_{value}" if count > 1 else value
            else:
                return value

        totcs[column] = totcs.apply(modify_value, axis=1)

    totcs.to_csv("CSV/processed_data.csv", index=False)
    logging.info("Script Execution Completed")
    
    

if __name__ == "__main__":
    main()
