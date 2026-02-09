# -*- coding: utf-8 -*-
"""
Created on Wed Jul 16 06:33:43 2025

@author: karup
"""

# -*- coding: utf-8 -*-
"""
Created on Wed Oct 11 15:15:32 2023

@author: karup
"""
import sqlite3
import pandas as pd
import logging
import os

# Configure logging
logging.basicConfig(
    filename='app.log',
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
)

logging.debug("EXECUTION START")

# SQLite DB connection
conn = sqlite3.connect("data/pod_allocation.db")
conn.row_factory = sqlite3.Row  # Enables dictionary-like access
cursor = conn.cursor()

# Truncate tables
cursor.execute("DELETE FROM ht_details;")
cursor.execute("DELETE FROM qp_details;")
# Read CSV
ht_details = pd.read_csv("CSV/final_results.csv")
qp_details = pd.read_csv("CSV/qp_details.csv")

# Helper to trim strings
def trim(value):
    return str(value).strip() if pd.notnull(value) else ''

# Insert records into ht_details
for _, row in ht_details.iterrows():
    sql = """
        INSERT INTO ht_details (emailid, course_code, city, student, shift, coursecount)
        VALUES (?, ?, ?, ?, ?, ?);
    """
    val = (
        trim(row['email']),
        trim(row['course_codes']),
        trim(row['city']).upper(),
        trim(row['program']),
        trim(row['shift']),
        str(row['coursecount'])
    )
    cursor.execute(sql, val)

conn.commit()
print("All rows inserted successfully into ht_details.")


for z in range(len(qp_details)):
    sql = """
        INSERT INTO qp_details (
            course_code,
            course_name,
            subject_name,
            hallticket_template_name,
            shift,
            course_count
        ) VALUES (?, ?, ?, ?, ?, ?);
    """
    val = (
        str(qp_details.loc[z, 'course_code']),
        str(qp_details.loc[z, 'coursename']),
        str(qp_details.loc[z, 'coursename']).upper(),
        str(qp_details.loc[z, 'HallTicket Template Name']),
        str(qp_details.loc[z, 'shift']),
        str(qp_details.loc[z, 'course_count'])
    )
    cursor.execute(sql, val)
    conn.commit()

conn.commit()
print("All rows inserted successfully into qp_details.")

# QP BUNDLE MAPPING FUNCTION
def qp_bundle():
    # Read ht_details
    cursor.execute("""
        SELECT course_code, coursecount, shift
        FROM ht_details
        WHERE course_name IS NULL
        GROUP BY course_code, coursecount, shift
    """)
    results = cursor.fetchall()

    for row in results:
        course_code = row['course_code']
        coursecount = row['coursecount']
        shift = row['shift']
        course_parts = course_code.split(',')

        # Build dynamic query for SQLite
        like_clauses = " AND ".join([f"course_code LIKE ?" for _ in course_parts])
        query = f"""
            SELECT * FROM qp_details
            WHERE shift = ? AND course_count = ? AND {like_clauses}
            LIMIT 1
        """
        values = [shift, str(coursecount)] + [f"%{part.strip()}%" for part in course_parts]
        cursor.execute(query, values)
        match = cursor.fetchone()

        if match:
            update_sql = """
                UPDATE ht_details
                SET course_name = ?, subject_name = ?, hallticket_template_name = ?
                WHERE coursecount = ? AND course_code = ? AND shift = ?
            """
            update_values = (
                match['course_name'],
                match['course_name'],
                match['hallticket_template_name'],
                coursecount,
                course_code,
                shift
            )
            cursor.execute(update_sql, update_values)
            conn.commit()

qp_bundle()

####### NOT REQUIRED

# # Fetch unmatched ht_details
# ht_query = """
#     SELECT * FROM ht_details
#     WHERE course_name IS NULL
#     AND course_code NOT IN ('DS QUALIFIER','ES QUALIFIER','DS REATTEMPT','ES REATTEMPT');
# """
# ht_df = pd.read_sql(ht_query, conn)

# # Fetch QP details
# qp_df = pd.read_sql("SELECT * FROM qp_details;", conn)

# # Matching logic
# def match_courses(row):
#     student_courses = set(row["course_code"].split(","))
#     matching_qp = qp_df[qp_df["course_code"].apply(lambda x: bool(student_courses.intersection(set(x.split(",")))))]

#     if not matching_qp.empty:
#         max_qp = matching_qp.loc[matching_qp["course_code"].str.split(",").str.len().idxmax()]
#         qp_courses = set(str(max_qp["course_code"]).split(","))
#         matched = student_courses.intersection(qp_courses)
#         not_matched = student_courses.difference(qp_courses)
#         return ",".join(matched), ",".join(not_matched)
#     else:
#         return "", ""

# # Apply matching logic
# ht_df[["matched", "not_matched"]] = ht_df.apply(match_courses, axis=1, result_type="expand")

# # Export unmatched report
# csv_path = "CSV/ht_qp_matching.csv"
# ht_df.to_csv(csv_path, index=False)
# print(f"CSV file exported: {csv_path}")

# Export final ht_details table
final_df = pd.read_sql("SELECT * FROM ht_details;", conn)
final_df.to_csv("CSV/dual_handle_ht_data.csv", index=False)
print("Final ht_details exported to CSV.")

# Close DB connection
conn.close()
