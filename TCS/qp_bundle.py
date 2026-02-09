import logging
from google.cloud import bigquery
import pandas as pd
import sys
import yaml
import numpy as np

# Configure logging
log_file = "execution_log.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)],
)

# Constants
programs = ["DAD","DS","ES"]
course_limit_per_session = 4
exam = "QUIZ1"
term_code = "F1-2025"
dad_qualifier_term_code = "F2-2025"
max_course_count_in_qp_bundle = 15
shift = ["AN"]

applicable_course_in_exam = [
    'CS3004', 'CS3001', 'CS3003', 'CS3002', 'GN3001', 'DA5001', 'MS3034', 'DA5013', 'MS3033', 'MS4001',
    'CS3005', 'BT4001', 'DA5007', 'CS5002', 'CS5001', 'BT4002', 'MS4003', 'CS5003', 'MA2001', 'MA3012',
    'CS4022', 'CS2006', 'MS2002', 'CS2005', 'MS2001', 'CS2003', 'CS2007', 'CS2004', 'CS2002', 'CS2008',
    'CS2001', 'SE2002', 'SE2001', 'CS1002', 'HS1001', 'CS1001', 'MA1002', 'MA1001', 'HS1002', 'MA1004',
    'MA1003', 'MA2101', 'EE2101', 'CS2102', 'EE2102', 'EE3101', 'EE3103', 'EE2103', 'EE3102', 'HS1101',
    'MA1101', 'EE1101', 'CS1101', 'HS1102', 'CS1102', 'EE1102', 'EE1103', 'CS2101'
]

applicable_course_registration_type_in_exam = [
    "REPEAT_FULL_COURSE", "NEW_COURSE", "IMPROVEMENT",
    "REPEAT_END_TERM_ONLY", "REPEAT_OPPE_AND_EMD_TERM_ONLY"
]

applicable_course_in_exam_str = ", ".join(f"'{c}'" for c in applicable_course_in_exam)
applicable_course_registration_type_in_exam_str = ", ".join(f"'{t}'" for t in applicable_course_registration_type_in_exam)

# Read query.yaml path from command line or default
query_path = sys.argv[1] if len(sys.argv) > 1 else "C:/ksams/AllConfig/Query/query.yaml"
queryfile = yaml.safe_load(open(query_path))

# Optional output path
output_path = sys.argv[2] if len(sys.argv) > 2 else "student_course_list.csv"

def init_bigquery_client(program):
    key_path = f"C:/ksams/AllConfig/Bigquery/{program}_BIGQUERY.json"
    return bigquery.Client.from_service_account_json(key_path)

def query_bigquery(client, query):
    try:
        query_job = client.query(query)
        results = query_job.result()
        data = pd.DataFrame([dict(row) for row in results]) if results.total_rows > 0 else pd.DataFrame()
        return data
    except Exception as e:
        logging.error(f"BigQuery query failed: {e}")
        return pd.DataFrame()

def qp_bundle_data(program, client, db, term_code, exam, dad_qualifier_term_code, queryfile, table_name):
    try:
        if exam in ["QUIZ1", "QUIZ2"]:
            query = str(queryfile.get("BIGQUERY_STUDENT_COURSE_APPLICABLE_COURSE_QUERY", "")).format(
                term_code=term_code, db=db,
                applicable_course_in_exam_str=applicable_course_in_exam_str,
                applicable_course_registration_type_in_exam_str=applicable_course_registration_type_in_exam_str
            )
        elif exam == "EXAM":
            query = str(queryfile.get("BIGQUERY_ELIGIBLE_AND_APPLICABLE_COURSE_QUERY", "")).format(
                term_code=term_code, db=db, applicable_course_in_exam_str=applicable_course_in_exam_str
            )
        else:
            logging.warning(f"Unsupported exam type: {exam}")
            return pd.DataFrame()

        sc_results = query_bigquery(client, query)
        if not sc_results.empty:
            sc_results["program"] = program
            sc_results["session"] = ""

        return sc_results

    except Exception as e:
        logging.error(f"Error in qp_bundle_data for {program}: {str(e)}")
        return pd.DataFrame()

def main():
    all_results = []

    for program in programs:
        client = init_bigquery_client(program)
        db = "PRODUCTION_DS_WAREHOUSE" if program == "DS" else "PRODUCTION_DATABASE"
        table_name = "DiplomaJoiningApplication" if program == "DAD" else "JoiningApplication"

        program_data = qp_bundle_data(program, client, db, term_code, exam, dad_qualifier_term_code, queryfile, table_name)
        if not program_data.empty:
            all_results.append(program_data)

    if not all_results:
        logging.warning("No data retrieved from BigQuery.")
        return

    merged_dict = pd.concat(all_results, ignore_index=True)

    # Load course list from Google Sheet
    course_list = pd.read_csv(
        "https://docs.google.com/spreadsheets/d/e/2PACX-1vQJnDcOoSnpZY-Yfvw49Mnl8FYEfqlym8PqXJk751h9cuVSiPXbdbwLzv1hnWH39MeuLVgBR0jDnNhK/pub?gid=1022517771&single=true&output=csv"
    )

    required_columns = {"Level", "Course_code", "program_level"}
    if not required_columns.issubset(course_list.columns):
        logging.error(f"Missing required columns in course list CSV: {required_columns - set(course_list.columns)}")
        return

    student_wise_course_list_with_level = merged_dict.merge(
        course_list[["Level", "Course_code", "program_level"]],
        how="left",
        left_on="course_code",
        right_on="Course_code",
    )

    # Add new column: concat(program_level, Level)
    student_wise_course_list_with_level["program_level_with_level"] = (
        student_wise_course_list_with_level["program_level"].astype(str)
        + "_" +
        student_wise_course_list_with_level["Level"].astype(str)
    )

    # Count distinct courses per program_level_with_level
    program_level_with_level_counts = (
        student_wise_course_list_with_level
        .drop_duplicates(subset=["program_level_with_level", "course_code"])
        .groupby("program_level_with_level")
        .size()
        .reset_index(name="program_level_with_level_count")
    )

    student_wise_course_list_with_level = student_wise_course_list_with_level.merge(
        program_level_with_level_counts, on="program_level_with_level", how="left"
    )

    # Count how many times each course appears
    course_code_count = (
        student_wise_course_list_with_level["course_code"]
        .value_counts()
        .reset_index()
        .rename(columns={"index": "course_code", "course_code": "total_course_enrollments"})
    )

    # Count number of courses per student
    student_course_count = (
        student_wise_course_list_with_level
        .groupby(["email", "program_level"])["course_code"]
        .count()
        .reset_index()
        .rename(columns={"course_code": "total_courses_per_student"})
    )

    # Merge counts back
    student_wise_course_list_with_level = student_wise_course_list_with_level.merge(
        course_code_count, on="course_code", how="left"
    ).merge(
        student_course_count, on=["email", "program_level"], how="left"
    )

    logging.info(f"Total students processed: {student_wise_course_list_with_level['email'].nunique()}")
    logging.info(f"Total courses processed: {student_wise_course_list_with_level['course_code'].nunique()}")

    # Quiz Paper (QP) Bundle Logic
    qp_bundle_list = {}

    if len(shift) == 1:
        qp_bundle_list = (
            student_wise_course_list_with_level
            .groupby(["Course_code", "program_level_with_level", "program_level_with_level_count", "total_course_enrollments"])
            .size()
            .reset_index(name="count")
        )

        print(qp_bundle_list.head())
        print("K")

        # Filter groups where course count is within the bundle limit
        filtered = qp_bundle_list[qp_bundle_list["program_level_with_level_count"] <= max_course_count_in_qp_bundle]

        # Merge Course_codes into a bundle string
        qp_bundle = (
            filtered
            .groupby("program_level_with_level")["Course_code"]
            .apply(lambda x: ",".join(x))
            .reset_index(name="merged_courses")
        )

        print(qp_bundle)

    # Save final student-course data
    student_wise_course_list_with_level.to_csv(output_path, index=False)
    logging.info(f"Student course list written to: {output_path}")

if __name__ == "__main__":
    main()
