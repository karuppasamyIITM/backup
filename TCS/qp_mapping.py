# -*- coding: utf-8 -*-
"""
Created on Wed Oct 11 15:15:32 2023

@author: karup
"""
import mysql.connector
import pandas as pd 
import logging

# Configure the logging settings
logging.basicConfig(
    filename='app.log',     # Name of the log file
    level=logging.DEBUG,     # Set the logging level
    format='%(asctime)s - %(levelname)s - %(message)s',  # Format for log messages
)

# Example log messages
logging.debug("EXECUTION START")

#DB Connection Start
mydb = mysql.connector.connect(
  host="localhost",
  user="root",
  password="",
  database="pod_allocation"
)
mycursor = mydb.cursor(dictionary=True)

sql="TRUNCATE TABLE ht_details;"
mycursor.execute(sql,)
    
# sql="TRUNCATE TABLE qp_details;"
# mycursor.execute(sql,)
ht_details = pd.read_csv("CSV/final_results.csv")
# ht_details.columns()
# Optional: define a safe trim function
def trim(value):
    return str(value).strip() if pd.notnull(value) else ''

# Insert records
for _, row in ht_details.iterrows():
    sql = """
        INSERT INTO ht_details (Emailid, course_code, City, Student, shift, coursecount)
        VALUES (%s, %s, %s, %s, %s, %s);
    """
    val = (
        trim(row['email']),
        trim(row['course_codes']),
        trim(row['city']).upper(),
        trim(row['program']),
        trim(row['shift']),
        str(row['coursecount'])
    )
    mycursor.execute(sql, val)

mydb.commit()
print("All rows inserted successfully.")

qp_details = "CSV/qp_details.csv"
qp_details = pd.read_csv(qp_details)  
for z in range(len(qp_details)): 
    sql = "INSERT INTO qp_details(course_code, coursename, `Subject Name`, `HallTicket Template Name`, shift, course_count) VALUES (%s, %s, %s, %s, %s,%s);"#student-program
    val = (
        str(qp_details.loc[z, 'course_code']),
        str(qp_details.loc[z, 'coursename']),
        str(qp_details.loc[z, 'coursename']).upper(),  
        str(qp_details.loc[z, 'HallTicket Template Name']),
        str(qp_details.loc[z, 'shift']),
        str(qp_details.loc[z, 'course_count'])
    ) 
    mycursor.execute(sql, val)
    mydb.commit()
def qp_bundle():
## QP BUNDLE MAPPING
    sql="SELECT course_code,coursecount,shift,SUBSTRING_INDEX((SUBSTRING_INDEX(course_code,',',1)),',',-1) AS course1, SUBSTRING_INDEX((SUBSTRING_INDEX(course_code,',',2)),',',-1) AS course2, SUBSTRING_INDEX((SUBSTRING_INDEX(course_code,',',3)),',',-1) AS course3, SUBSTRING_INDEX((SUBSTRING_INDEX(course_code,',',4)),',',-1) AS course4 FROM ht_details  WHERE coursename IS NULL GROUP BY course_code,coursecount,shift"
    mycursor.execute(sql,)
    myresult = mycursor.fetchall()
    for xy in myresult:
        logging.debug(xy['course_code'])
        sql="SELECT * FROM qp_details qp where shift= '"+xy['shift']+"' and qp.course_count= '"+str(xy['coursecount'])+"' and qp.course_code like '%"+str(xy['course1'])+"%' and qp.course_code like '%"+str(xy['course2'])+"%' and  qp.course_code like '%"+str(xy['course3'])+"%' and  qp.course_code like '%"+str(xy['course4'])+"%' limit 1"
        mycursor.execute(sql,)
        qp = mycursor.fetchone()
        
        if qp!=None:
            sql="UPDATE ht_details    SET coursename='"+str(qp['coursename'])+"',`Subject Name`='"+str(qp['coursename'])+"',`HallTicket Template Name`='"+str(qp['HallTicket Template Name'])+"' where coursecount= '"+str(xy['coursecount'])+"' and course_code = '"+str(xy['course_code'])+"' AND shift= '"+str(xy['shift'])+"'";
            # logging.debug(sql)
            mycursor.execute(sql,)    
            mydb.commit()
            
            
qp_bundle()
# Fetch HT Details from MySQL
ht_query = "SELECT * FROM `ht_details` WHERE `coursename` IS NULL AND `course_code` NOT IN ('DS QUALIFIER','ES QUALIFIER','DS REATTEMPT','ES REATTEMPT');"
ht_df = pd.read_sql(ht_query, mydb)

# Fetch QP Details from MySQL
qp_query = "SELECT * FROM qp_details"
qp_df = pd.read_sql(qp_query, mydb)

# Matching logic
def match_courses(row):
    student_courses = set(row["course_code"].split(","))
    # Find matching QP records where at least one course is in QP's course_code
    matching_qp = qp_df[qp_df["course_code"].apply(lambda x: bool(student_courses.intersection(set(x.split(",")))))]
    if not matching_qp.empty:
        # Select the QP with the most courses in the bundle
        max_qp = matching_qp.loc[matching_qp["course_code"].str.split(",").str.len().idxmax()]
        qp_courses = set(max_qp["course_code"].split(","))
        matched = student_courses.intersection(qp_courses)
        not_matched = student_courses.difference(qp_courses)
        return (   
            ",".join(matched), 
            ",".join(not_matched)
        )
    else:
        return "", "", "", "", row["course_code"]


# # Apply matching logic
# ht_df[["matched", "not_matched"]] = ht_df.apply(match_courses, axis=1, result_type="expand")
# # Export to CSV
# csv_path = "CSV/ht_qp_matching.csv"
# ht_df.to_csv(csv_path, index=False)
# print(f"CSV file exported: {csv_path}")
# # Close the MySQL connection


# mn = pd.read_csv(csv_path)  
# for z in range(len(mn)): 
#     sql="UPDATE ht_details    SET course_code='"+str(mn.loc[z, 'matched'])+"' where Emailid= '"+str(mn.loc[z, 'Emailid'])+"' and Student = '"+str(mn.loc[z, 'Student'])+"' AND shift= '"+str(mn.loc[z, 'shift'])+"'";
#     mycursor.execute(sql,)    
#     mydb.commit()
    
#     sql = """
#     INSERT INTO ht_details (Emailid, City, shift, course_code, coursecount, Student) 
#     VALUES (%s, %s, %s, %s, %s, %s)
#     """
#     values = (
#        str(mn.loc[z, 'Emailid']),
#         str(mn.loc[z, 'City']),
#         str(mn.loc[z, 'shift']),
#         str(mn.loc[z, 'not_matched']),
#         str(mn.loc[z, 'coursecount']),
#         str(mn.loc[z, 'Student'])
#     )
#     mycursor.execute(sql, values)
#     mydb.commit()
# qp_bundle()

ht_query = "SELECT * FROM `ht_details`;"
ht_df = pd.read_sql(ht_query, mydb)
ht_df.to_csv('CSV/dual_handle_ht_data.csv', index=False)


# Close the MySQL connection
mydb.close()