from google.cloud import bigquery
from numpy import concatenate
import pandas as pd
from collections import defaultdict
import yaml
import json
from datetime import datetime
from numpy import concatenate


sm_dict = defaultdict(lambda: {'potential_lit': []})
# INPUTS
CURRENT_TERM_REGISTRATION_ENABLE=0
pre_term=""
current_term_code="F3-2025"

foundation_course = ['CS1001', 'CS1002', 'HS1001', 'HS1002', 'MA1001', 'MA1002', 'MA1003', 'MA1004']
diploma_course = ['CS2001', 'CS2002', 'CS2003', 'CS2003P', 'CS2005', 'CS2006', 'CS2006P', 'SE2001', 'CS2004', 'CS2007', 'CS2008', 'CS2008P', 'MS2001', 'SE2002','DA2001', 'DA2001P','MS2002', 'MS2001P']
diploma_project_only=['CS2003P','CS2006P', 'CS2008P', 'MS2001P', 'DA2001P']

ds_course=['CS2004', 'CS2007', 'CS2008', 'CS2008P', 'MS2001',  'SE2002']
ds_basket1=['DA2001', 'DA2001P']
ds_basket2=['MS2002', 'MS2001P']


dp_course=['CS2001', 'CS2002', 'CS2003', 'CS2003P', 'CS2005', 'CS2006', 'CS2006P', 'SE2001']



# diploma_course = ['CS2001', 'CS2002', 'CS2003', 'CS2003P', 'CS2005', 'CS2006', 'CS2006P', 'SE2001', 'CS2004', 'CS2007', 'CS2008', 'CS2008P', 'MS2001', 'SE2002']
diploma_course_only = ['CS2001', 'CS2002', 'CS2003',  'CS2005', 'CS2006',  'SE2001', 'CS2004', 
                  'CS2007', 'CS2008', 'MS2001', 'MS2002',  'SE2002','DA2001']
diploma_project_only=['CS2003P',   'CS2006P', 'CS2008P', 'MS2001P','DA2001P']

ds_course_only=[ 'CS2004', 'CS2007', 'CS2008',  'MS2001', 'MS2002',  'SE2002','DA2001']
dp_course_only=['CS2001', 'CS2002', 'CS2003',  'CS2005', 'CS2006',  'SE2001']
ds_project_only=['CS2008P', 'MS2001P','DA2001P']
dp_project_only=['CS2003P', 'CS2006P']



# Set up BigQuery client
key_path = "C:/ksams/AllConfig/Bigquery/DS_BIGQUERY.json"
client = bigquery.Client.from_service_account_json(key_path)
queryfile = yaml.safe_load(open("C:/ksams/AllConfig/Query/query.yaml"))
 # Qualifier score validity check 
def get_qualifier_valid_upto_term(yr_of_passing, passed_term, attempt1_attempt2):   
    
    # print("yr_of_passing : ",yr_of_passing)
    # print("passed_term : ",passed_term)
    # print("attempt1_attempt2 : ",attempt1_attempt2)
    try: 
        yr_of_passing = int(yr_of_passing)
    except (ValueError, TypeError):
        yr_of_passing = None 
        
    try:
        passed_year = int(passed_term[3:])
    except (ValueError, TypeError):
        passed_year = None
    # print("passed_year : ",passed_year)
    if yr_of_passing is not None and passed_year is not None:
        year_difference = yr_of_passing - passed_year
    else:
        year_difference = 0  
    # print("year_difference : ",year_difference)
    if yr_of_passing is not None:
        if year_difference > 0:
            temp_value = get_term_order_code("F2-" + str(yr_of_passing))
            qualifier_valid_upto_term = get_term_order_code(int(temp_value) + 2)
        elif year_difference == 0:
            if (get_term_order_code(passed_term)%3)==0:
                temp_value = get_term_order_code(passed_term)
            else:
                temp_value = get_term_order_code("F2-" + str(yr_of_passing))
                
                
                
            
            if (int(temp_value)%3)==1:
                qualifier_valid_upto_term = get_term_order_code(int(temp_value) + 2)
            else:
                qualifier_valid_upto_term = get_term_order_code(int(temp_value) + (3 if attempt1_attempt2 == "Attempt2" else 2))
        else:
            temp_value = get_term_order_code(passed_term)
            qualifier_valid_upto_term = get_term_order_code(int(temp_value) + (3 if attempt1_attempt2 == "Attempt2" else 2))

        
        # print("qualifier_valid_upto_term : ",qualifier_valid_upto_term)
        # print("-----------------------------------")
        return qualifier_valid_upto_term
    else:
        return None  # or handle the case where yr_of_passing is invalid

# level and course completion check
def check_course_completion(email, course_list, sm_dict):
    missing_courses = [course for course in course_list if course not in sm_dict[email]['passed_course_and_min_term']]
    if not missing_courses:
        completed_courses = {course: sm_dict[email]['passed_course_and_min_term'][course] 
                             for course in course_list if course in sm_dict[email]['passed_course_and_min_term']}
        max_course = max(completed_courses, key=completed_courses.get)
        max_term_order = completed_courses[max_course]
        missing_courses = ""
    else:
        max_term_order = "N/A"
    return missing_courses, max_term_order 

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

def get_term_order_code(value):
    FIRST_TERM = ("F1", 2021)
    first_quarter, first_year = FIRST_TERM

    if isinstance(value, int):  # Convert term_order -> term_code
        return f"F{(value - 1) % 3 + 1}-{first_year + (value - 1) // 3}"
    if isinstance(value, str):
        if "-" not in value:  # Handle cases where value is not in "F1-2025" format
            return "N/A"
        quarter, year = value.split('-')
        return (int(year) - first_year) * 3 + int(quarter[1])
    return "N/A"
  
def convert_to_dict(d):
    if isinstance(d, defaultdict):
        d = {key: convert_to_dict(value) for key, value in d.items()}
    return d

def ensure_list(x):
    if isinstance(x, str):
        return [x] if x else []
    return x if isinstance(x, list) else []

def get_overall_max_term(*terms):
    """Return the max numeric term among given values, ignoring 'N/A'."""
    valid_terms = [t for t in terms if isinstance(t, (int, float)) or str(t).isdigit()]
    return max(valid_terms) if valid_terms else "N/A"

def concate_str(a, b):
    """Safely concatenate two comma-separated strings."""
    parts = [x for x in [a.strip(','), b.strip(',')] if x]
    return ','.join(parts)

current_term_order = get_term_order_code(current_term_code) #F1-2025
#Student Document query execution
query = str(queryfile['STUDENT_HISTORY']["STUDENT_COMPLETION_CERTIFICATE"])
sd_results = query_bigquery(client, query) 
if not sd_results.empty:
    sd_results = sd_results.groupby('email').apply(lambda x: dict(zip(x['student_document_type'], x['term_code']))).to_dict()
else:
    sd_results = {}
#Current Term Registartion Document query execution
if CURRENT_TERM_REGISTRATION_ENABLE == 1:
    if pre_term=="":
        query = str(queryfile['STUDENT_HISTORY']["STUDENTCOURSE_STUDENTPROJECT_QUERY"]).format(current_term_order=current_term_order)
    else:
        current_term_order = get_term_order_code(pre_term)
        query = str(queryfile['STUDENT_HISTORY']["STUDENTCOURSE_STUDENTPROJECT_QUERY"]).format(current_term_order=current_term_order)
        
    sc_sp_results = query_bigquery(client, query)
    
    course_mapping = sc_sp_results.groupby('email')['course_code'].apply(list).to_dict()
    course_mapping_df = sc_sp_results.groupby('email').agg({'course_code': list}).reset_index()
    email_counts = sc_sp_results['email'].value_counts().reset_index()
    email_counts.columns = ['email', 'registered_cp_count']
    email_counts_df = email_counts.merge(course_mapping_df, on='email', how='left')
    

    query = str(queryfile['STUDENT_HISTORY']["APPLICATION_QUERY"]).format(current_term_order=current_term_order)
    cta_results = query_bigquery(client, query)

    if not cta_results.empty:
        cta_results = cta_results[['email', 'applying_level']].drop_duplicates(subset='email')
        cta_results = cta_results.merge(email_counts_df, on='email', how='left').fillna({'registered_cp_count': 0})
        cta_results['current_term_status'] = cta_results['registered_cp_count'].apply(
            lambda x: "RKA registered" if x == 0 else "Registered"
        )
        cta_dict_normal = cta_results.set_index('email').to_dict(orient='index')
    else:
        cta_dict_normal = {}
        
    current_term_order -= 1
    
# Application Overall term query execution
query = str(queryfile['STUDENT_HISTORY']["OVER_ALL_TERM_APPLICATION_QUERY"]).format(current_term_order=current_term_order)
overall_app_results = query_bigquery(client, query)
print(overall_app_results)
if not overall_app_results.empty:
    # Keep relevant columns and normalize email + applying_level for robust matching
    overall_app_results = overall_app_results[['email', 'term_order', 'applying_level']].dropna(subset=['email', 'term_order']).copy()
    overall_app_results['term_order'] = pd.to_numeric(overall_app_results['term_order'], errors='coerce')
    overall_app_results['email_norm'] = overall_app_results['email'].astype(str).str.strip().str.lower()
    overall_app_results['applying_level_norm'] = overall_app_results['applying_level'].astype(str).str.strip().str.upper()

    # Group by normalized email and applying_level, get distinct sorted term_orders and min per level
    agg = overall_app_results.groupby(['email_norm', 'applying_level_norm'])['term_order'].agg(
        term_orders=lambda s: sorted(list({int(x) for x in s.dropna().astype(int)})),
        term_started='min'
    ).reset_index()

    # Convert to nested dict keyed by normalized email: email_norm -> {LEVEL: {term_orders: [...], term_started: min}}
    overall_app_results = {}
    for _, row in agg.iterrows():
        email_norm = row['email_norm']
        level = row['applying_level_norm']
        if email_norm not in overall_app_results:
            overall_app_results[email_norm] = {}
        overall_app_results[email_norm][level] = {
            'term_orders': row['term_orders'],
            'term_started': int(row['term_started']) if not pd.isna(row['term_started']) else None
        }
else:
    overall_app_results = {}

# Debug: Display sample emails and check specific ones
print(f"\n=== Overall App Results Debug ===")
print(f"Total emails in overall_app_results: {len(overall_app_results)}")
print(f"\nSample (first 3 emails):")
for i, (email, levels) in enumerate(list(overall_app_results.items())[:3]):
    print(f"  {email}:")
    for level, data in levels.items():
        print(f"    {level}: term_orders={data['term_orders']}, term_started={data['term_started']}")

# Check specific test emails
# test_emails = ['harshvardhancvbokaro@gmail.com', 'sumanmahiyalkaur@gmail.com']
# for test_email in test_emails:
#     test_email_norm = test_email.strip().lower()
#     if test_email_norm in overall_app_results:
#         print(f"\n{test_email} FOUND:")
#         for level, data in overall_app_results[test_email_norm].items():
#             print(f"  {level}: {data}")
#     else:
#         print(f"\n{test_email} NOT FOUND in overall_app_results")
# print("=================================\n")
    
   
    
#jee student
query = str(queryfile['STUDENT_HISTORY']["APPROVED_JEE_DOCUMENT_QUERY"])
jee_student_data = query_bigquery(client, query)
if not jee_student_data.empty:
    jee_student_data = jee_student_data.drop_duplicates(subset=['email'])
    jee_student_emails = jee_student_data.set_index('email').to_dict(orient='index')
else:
    jee_student_emails = {}
    

#Student Mark query execution
query = str(queryfile['STUDENT_HISTORY']["STUDENT_MARK_PROJECT_MARK"])
sm_results = query_bigquery(client, query)
sm_dict = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))

for _, row in sm_results.iterrows():
    email = row['email']
    test_code = row['test_code']
    term_code = row['term_code']
    term_order = row['term_order']
    course_code = row['course_code']
    marks = row['marks']
    grade = row['grade']
    result = row['result']
    
    sm_dict[email]['full_name']=row['full_name']
    sm_dict[email]['dob']=row['dob']
    sm_dict[email]['mobile']=row['mobile']
    sm_dict[email]['student_email']=row['student_email']
    sm_dict[email]['roll_number']=row['roll_number']
    sm_dict[email]['year_of_passing']=row['year_of_passing']
    sm_dict[email]['gender']=row['gender']
    sm_dict[email]['age']=row['age']
    sm_dict[email]['country']=row['country']
    sm_dict[email]['state']=row['state']
    sm_dict[email]['city']=row['city']
    sm_dict[email]['current_level']=row['current_level']
    sm_dict[email]['student_status']=row['student_status']
    sm_dict[email]['category']=row['category']
    sm_dict[email]['family_income']=row['family_income']

    # Populate nested dictionary with student information
    if test_code == "CGPA":
        sm_dict[email]['cgpa'][term_order] = marks
    if test_code == "QUALIFIER":
        sm_dict[email][test_code][term_order] = result
        sm_dict[email]['no_of_qualifier_exam_attempted'] = len(sm_dict[email][test_code])
    
        # ✅ Only set Attempt1 if not already Attempt2
        if sm_dict[email].get('attempt1_attempt2') != "Attempt2":
            sm_dict[email]['attempt1_attempt2'] = "Attempt1"
    
        if result == "P":
            sm_dict[email]['passed_term'] = term_code
            sm_dict[email]['passed_term_order'] = term_order
            sm_dict[email]['qualifier_mark'] = marks
            sm_dict[email]['type_of_student'] = 'JEE' if email in jee_student_emails else 'Non-JEE'
    
    elif test_code == "QUALIFIER2" and result == "P":
        sm_dict[email]['attempt1_attempt2'] = "Attempt2"
    
    elif test_code == "QUALIFIER_ELIGIBLE_WEEK" and str(marks) == "3": 
        sm_dict[email]['attempt1_attempt2'] = "Attempt2"
    
   
    
    
    # Student mark data processing like term,diploma started and completed , student status
    if test_code == "COURSE_SCORE" and course_code is not None and course_code != "" and grade!="NA":
        sm_dict[email]['term_wise_registered'][term_order][course_code] = grade
        sm_dict[email]["final_term_registered"]=max(sm_dict[email]['term_wise_registered'])
        if 'course_project_taken_term' not in sm_dict[email]:
            sm_dict[email]['course_project_taken_term'] = []
        sm_dict[email]['course_project_taken_term'].append(term_order)
        
        if 'course_project_taken_term' in sm_dict[email]:
            sm_dict[email]['course_project_taken_term'] = sorted(set(sm_dict[email]['course_project_taken_term']))
        else:
            sm_dict[email]['course_project_taken_term'] = []
        #2025-11-25
        #sm_dict[email]['term_started'] = min(sm_dict[email]['course_project_taken_term'])
        
        if 'diploma_course_project_taken_term' not in sm_dict[email]:
            sm_dict[email]['diploma_course_project_taken_term'] = []
            
        if  course_code in diploma_course:
            sm_dict[email]['diploma_course_project_taken_term'].append(term_order)
        #2025-11-25  
        # if sm_dict[email]['diploma_course_project_taken_term']:
        #     sm_dict[email]['diploma_started'] = min(sm_dict[email]['diploma_course_project_taken_term'])
        # else:
        #     sm_dict[email]['diploma_started'] = None     
        
        if 'degree_course_project_taken_term' not in sm_dict[email]:
            sm_dict[email]['degree_course_project_taken_term'] = []
            
        if course_code not in diploma_course and course_code not in foundation_course:
            sm_dict[email]['degree_course_project_taken_term'].append(term_order)
            # sm_dict[email].setdefault('degree_course_project_taken_term', []).append(term_order)

            
        if sm_dict[email]['degree_course_project_taken_term']:
            sm_dict[email]['degree_started'] = min(sm_dict[email]['degree_course_project_taken_term'])
        else:
            sm_dict[email]['degree_started'] = None
        
    if test_code == "COURSE_SCORE" and grade in ["A", "B", "C", "D", "E", "S"] and course_code is not None and course_code != "":
        sm_dict[email]['term_wise_passed'][term_order][course_code] = grade
        if 'passed_course' not in sm_dict[email]:
            sm_dict[email]['passed_course'] = []
        sm_dict[email]['passed_course'].append(course_code) 
        if 'potential_list' not in sm_dict[email]:
            sm_dict[email]['potential_list'] = []
        sm_dict[email]['potential_list'].append(course_code)
        
        if course_code in sm_dict[email]['passed_course_and_min_term']:
          sm_dict[email]['passed_course_and_min_term'][course_code] = min(sm_dict[email]['passed_course_and_min_term'][course_code], term_order)
          if (term_order == 3 or term_order == 4) and (course_code == "CS2003" or course_code == "CS2006" or course_code == "CS2008" or course_code == "MS2001"):
              sm_dict[email]['passed_course_and_min_term'][course_code + "P"] = min(sm_dict[email]['passed_course_and_min_term'][course_code], term_order)
              sm_dict[email]['potential_list'].append(course_code + "P")
        else:
          sm_dict[email]['passed_course_and_min_term'][course_code] = term_order
          if (term_order == 3 or term_order == 4) and (course_code == "CS2003" or course_code == "CS2006" or course_code == "CS2008" or course_code == "MS2001"):
              sm_dict[email]['passed_course_and_min_term'][course_code + "P"] = term_order
              sm_dict[email]['potential_list'].append(course_code + "P")
                    
sm_dict_normal = convert_to_dict(sm_dict)
term_columns = []
for term_order in range(1, current_term_order + 1):  
    if term_order <= current_term_order:
        term_label = f"{get_term_order_code(term_order)}"
        term_columns.extend([
            f"{term_label} registered",  
            f"{term_label} Course Taken",
            f"{term_label} passed"       
        ])       
# Extract term_started and diploma_started from overall_app_results #2025-11-25
for email in list(sm_dict.keys()):
    email_norm = str(email).strip().lower()
    if email_norm in overall_app_results:
        levels = overall_app_results[email_norm]
        # Get term_started from FOUNDATION level (LEVEL names are normalized to upper)
        if 'FOUNDATION' in levels:
            sm_dict[email]['term_started'] = levels['FOUNDATION']['term_started']
        # Get diploma_started from DIPLOMA level
        if 'DIPLOMA' in levels:
            sm_dict[email]['diploma_started'] = levels['DIPLOMA']['term_started']
        # If FOUNDATION missing but any level exists, set term_started to min across levels
        if 'term_started' not in sm_dict[email] or sm_dict[email].get('term_started') is None:
            all_starts = [v.get('term_started') for v in levels.values() if v.get('term_started') is not None]
            if all_starts:
                sm_dict[email]['term_started'] = min(all_starts)

# Compile final output data
output_data = [] 

# print(sm_dict)
for email, student_data in sm_dict.items():
    if isinstance(student_data, dict):
        print(email)
        # print(sm_dict[email]['potential_list'])
        print("term_started : ",student_data.get('term_started', 'N/A'))
        print("diploma_started : ",student_data.get('diploma_started', 'N/A'))
        email_address = email
        status_reason =""
        term_started = student_data.get('term_started', 'N/A')
        diploma_started = student_data.get('diploma_started', 'N/A')
        degree_started = student_data.get('degree_started', 'N/A')
        passed_term = student_data.get('passed_term', 'N/A')
        yr_of_passing = student_data.get('year_of_passing', 'N/A')
        yr_of_passing = int(passed_term[-4:]) if (yr_of_passing in [None, 'N/A'] and passed_term and passed_term[-4:].isdigit()) else yr_of_passing
        cgpa=0
        if 'cgpa' in sm_dict[email] and sm_dict[email]['cgpa']:
            term_order_to_mark = sm_dict[email]['cgpa']
            max_term_order = max(term_order_to_mark)
            cgpa = term_order_to_mark[max_term_order]
        
        qualifier_mark = student_data.get('qualifier_mark', 'N/A')
        type_of_student = student_data.get('type_of_student', 'N/A')
        attempt1_attempt2 = student_data.get('attempt1_attempt2', 'Attempt1')
        status = student_data.get('status', 'N/A')
        
        print(student_data.get('passed_course', []))
        # passed_course_count = len(student_data.get('passed_course', [])) 
        print(student_data.get('passed_course', []))
        unique_courses, passed_course_count = list(set(student_data.get('passed_course', []))), len(set(student_data.get('passed_course', [])))
        # print(unique_courses)
        # print(passed_course_count)
        qualifier_valid_upto_term=get_qualifier_valid_upto_term(yr_of_passing, passed_term, attempt1_attempt2)#qualifier valitity check
        
        term_info = []
        for term_order in range(1, current_term_order + 1):  # Loop only up to current_term_order
            if term_started == "N/A" or term_started > term_order:
                term_info.extend(['N/A', 'N/A', 'N/A'])
            else:
                registered = "registered" if term_order in student_data.get('course_project_taken_term', []) else "not registered"
                coursetaken = len(student_data.get('term_wise_registered', {}).get(term_order, {}))
                passed = len(student_data.get('term_wise_passed', {}).get(term_order, {}))
                term_info.extend([registered, coursetaken, passed])
                
        #course completion
        ds_max_term_order=0 
        ds_missing_courses=[]
        
        foundation_missing_courses, foundation_max_term_order = check_course_completion(email, foundation_course, sm_dict)
        dp_missing_courses, dp_max_term_order = check_course_completion(email, dp_course, sm_dict)
        
        ds_missing_courses, ds_max_term_order = check_course_completion(email, ds_course, sm_dict)
        
        ds_basket1_missing_courses, ds_basket1_max_term_order = check_course_completion(email, ds_basket1, sm_dict)
        ds_basket2_missing_courses, ds_basket2_max_term_order = check_course_completion(email, ds_basket2, sm_dict)
        
        
        dp_missing_courses = ensure_list(dp_missing_courses)
       
       # Ensure all lists are valid
        ds_missing_courses = ensure_list(ds_missing_courses)
        ds_basket1_missing_courses = ensure_list(ds_basket1_missing_courses)
        ds_basket2_missing_courses = ensure_list(ds_basket2_missing_courses)

        print("ds_missing_courses:", ds_missing_courses)
        print("ds_basket1_missing_courses:", ds_basket1_missing_courses)
        print("ds_basket2_missing_courses:", ds_basket2_missing_courses)

        # Boolean flags for clarity
        has_ds_missing = bool(ds_missing_courses)
        has_b1_missing = bool(ds_basket1_missing_courses)
        has_b2_missing = bool(ds_basket2_missing_courses)
        # print(has_ds_missing, has_b1_missing, has_b2_missing)
        # Decision logic
        if (not has_ds_missing) and ((not has_b1_missing) or (not has_b2_missing)):
            # Case: no DS missing + one of the baskets is fully complete
            
            ds_max_term_order = get_overall_max_term(
                ds_max_term_order,
                ds_basket1_max_term_order,
                ds_basket2_max_term_order
            )
        else:
            # Case: some courses are missing in any of the three
            ds_max_term_order="N/A"
            combined = ds_missing_courses + ds_basket1_missing_courses + ds_basket2_missing_courses
            ds_missing_courses = sorted(set(combined))

        print("ds_max_term_order:", ds_max_term_order)
        print("ds_missing_courses:", ds_missing_courses)
        ds_missing_courses = ensure_list(ds_missing_courses)
        print("ds_missing_courses : ",ds_missing_courses)
        ds_basket1_missing_courses = ensure_list(ds_basket1_missing_courses)
        print("ds_basket1_missing_courses : ",ds_basket1_missing_courses)
        ds_basket2_missing_courses = ensure_list(ds_basket2_missing_courses)
        print("ds_basket2_missing_courses : ",ds_basket2_missing_courses)
        
        
        # if (not ds_missing_courses) and ((not ds_basket1_missing_courses) or (not ds_basket2_missing_courses)):
        #     ds_max_term_order = get_overall_max_term(ds_max_term_order, ds_basket1_max_term_order, ds_basket2_max_term_order)
        # else:
        #     ds_missing_courses = sorted(set(ds_missing_courses + ds_basket1_missing_courses + ds_basket2_missing_courses))
        # print("ds_max_term_order : ",ds_max_term_order)
        # print("ds_missing_courses : ",ds_missing_courses)
        
        both_diploma_max_term_order=0 
        both_diploma_missing_courses=[]
        if (not dp_missing_courses) and (not ds_missing_courses) and (not ds_basket1_missing_courses or not ds_basket2_missing_courses):
            both_diploma_max_term_order = get_overall_max_term(dp_max_term_order, ds_max_term_order, ds_basket1_max_term_order, ds_basket2_max_term_order)
        else:
            both_diploma_missing_courses = sorted(set(dp_missing_courses + ds_missing_courses + ds_basket1_missing_courses + ds_basket2_missing_courses))
            
            
            
        # both_diploma_missing_courses, both_diploma_max_term_order = check_course_completion(email, diploma_course, sm_dict)
        
        
        
        final_term_registered=student_data.get('final_term_registered', term_started)
        if term_started=="N/A" :
          student_status="QUALIFIER_STUDENT"
        else:
          student_status="ACTIVE_STUDENT"
          
        if CURRENT_TERM_REGISTRATION_ENABLE == 1:#
          current_term_data = cta_dict_normal.get(email_address, {})
          applying_level = current_term_data.get("applying_level", "N/A")
          registered_cp_count = current_term_data.get("registered_cp_count", 0)
          current_term_status = current_term_data.get("current_term_status", "N/A")
          current_term_taken_course = current_term_data.get("course_code", "")

          courses = course_mapping_df.loc[course_mapping_df['email'] == email_address,'course_code'].values
          current_taken_courses = courses[0] if len(courses) > 0 else []
          # student_data['potential_list'] = student_data.get('potential_list', []) + current_taken_courses
          student_data['potential_list'] = list(student_data.get('potential_list', [])) + current_taken_courses

          if email_address in course_mapping_df['email'].values:

            final_term_registered = current_term_order+1
            student_status="ACTIVE_STUDENT"
            if term_started=="N/A" :
                term_started=get_term_order_code(current_term_code)
            if (registered_cp_count>0 and passed_course_count>7):
                if diploma_started in [None, "None", "N/A", ""]:
                    if any(course in diploma_course for course in current_term_taken_course):
                        diploma_started = get_term_order_code(current_term_code)
                        
            if (registered_cp_count>0 and passed_course_count>20):
                if degree_started in [None, "None", "N/A", ""]:
                    if any(course not in diploma_course and course not in foundation_course for course in current_term_taken_course ):
                        degree_started = get_term_order_code(current_term_code)
        else:
          applying_level = "N/A"
          registered_cp_count = 0
          current_term_status = "N/A"
        student_data['potential_list'] = list(set(student_data['potential_list']))
        # Separate courses into two lists
        
        # print("potential_list : ",student_data['potential_list'])
        # print("diploma_project_only : ",diploma_project_only)
        in_diploma_project = [course for course in student_data['potential_list'] if course in diploma_project_only]
        not_in_diploma_project = [course for course in student_data['potential_list'] if course not in diploma_project_only]
        # print("in_diploma_project : ",in_diploma_project)
        # print("not_in_diploma_project : ",not_in_diploma_project)
        # Get counts
        potential_project_count_only = len(in_diploma_project)
        print(in_diploma_project)
        potential_course_count_only = len(not_in_diploma_project)
        db_student_status=student_data.get('student_status', 'N/A') 
        current_term_order = get_term_order_code(current_term_code)
        print("current_term_order :",current_term_order)
        print("final_term_registered :",final_term_registered)
        if term_started!="N/A" and (current_term_order-final_term_registered)>2:
            student_status="STRUCK_OFF_ROLLS"
        # if term_started!="N/A" and (current_term_order-final_term_registered)>5:
        #     student_status="FORCED_TO_QUIT"
        foundation_completed_term= foundation_max_term_order if foundation_max_term_order else "NC"   
        both_diploma_max_term_order= both_diploma_max_term_order if both_diploma_max_term_order else "NC"
        diploma_started =diploma_started if diploma_started else "N/A"
        degree_started=degree_started if degree_started else "N/A"
        
        print("foundation_completed_term : ",foundation_completed_term)
        print("both_diploma_max_term_order : ",both_diploma_max_term_order)
        print("diploma_started : ",diploma_started)
        print("degree_started : ",degree_started)
        print("current_term_order : ",current_term_order)
        print("potential_course_count_only : ",potential_course_count_only)
        print("potential_project_count_only : ",potential_project_count_only)
        
        print("1 : ",student_status)
        if CURRENT_TERM_REGISTRATION_ENABLE == 0:
            
           if foundation_completed_term != "NC" :
                print("2 : ",student_status)
                if potential_course_count_only<=8 and term_started!="N/A":
                    if term_started<11:
                        if ((term_started+6)<=current_term_order) and (potential_course_count_only<8):
                            student_status="WARNING"
                            status_reason = "7 terms in Foundation, courses < 8."
                        if ((term_started+7)<=current_term_order) and (potential_course_count_only>=4):
                            student_status="WARNING"
                            status_reason = "8 terms, courses >=4 but still <8."
                        if ((term_started+7)<=current_term_order) and (potential_course_count_only<4):
                            student_status="PROBATION"
                            status_reason = "8 terms, courses < 4 – very slow progress."
                        if ((term_started+8)<=current_term_order) and (potential_course_count_only<8):
                            student_status="FORCED_TO_QUIT"
                            status_reason = "9 terms, Foundation incomplete with <8 courses."
                        if ((term_started+8)<=current_term_order) and (potential_course_count_only==8) and foundation_completed_term =="NC":
                            student_status="FORCED_TO_QUIT"
                            status_reason = "Completed 8 courses but Foundation completion still NC 9 terms."
                    if term_started>10:
                        if ((term_started+2)<=current_term_order) and (potential_course_count_only<3):
                             student_status="WARNING"
                             status_reason = "3 terms in new Foundation, courses < 3."
                        if ((term_started+3)<=current_term_order) and (potential_course_count_only<4):
                             student_status="FORCED_TO_QUIT"
                             status_reason = "4 terms, courses < 4 – insufficient progress."
                        if ((term_started+5)<=current_term_order) and (potential_course_count_only<6):
                             student_status="FORCED_TO_QUIT"
                             status_reason = "6 terms, courses < 6 – poor progress."
                        if ((term_started+8)<=current_term_order) and (potential_course_count_only<8):
                            student_status="FORCED_TO_QUIT"
                            status_reason = "9 terms, Foundation incomplete with <8 courses."
                        if ((term_started+8)<=current_term_order) and (potential_course_count_only==8) and foundation_completed_term =="NC":
                            student_status="FORCED_TO_QUIT"
                            status_reason = "Completed 8 courses but Foundation completion still NC 9 terms."
                
                            
           if degree_started == "N/A":
               if both_diploma_max_term_order == "NC":
                    print("3 : ",student_status)
                    if potential_course_count_only>7 and potential_course_count_only<22 and diploma_started!="N/A" and diploma_started is not None:
                         print("Diploma")
                         if diploma_started<11:
                             print(diploma_started)
                             if ((diploma_started+8)<=current_term_order) and (potential_course_count_only<12) and (potential_project_count_only<4):
                                 student_status="WARNING"
                                 status_reason = "Diploma: 9 terms, <12 courses or <4 projects."
                             if ((diploma_started+9)<=current_term_order) and (potential_course_count_only<12) and (potential_project_count_only<4):
                                 student_status="PROBATION"
                                 status_reason = "Diploma: 10 terms, <12 courses and <4 projects."
                             if ((diploma_started+10)<=current_term_order) and (potential_course_count_only<16) and (potential_project_count_only<4):
                                student_status="PROBATION"
                                status_reason = "Diploma: 11 terms, <16 courses or <4 projects."
                             if ((diploma_started+11)<=current_term_order) and ((potential_course_count_only<20) or (potential_project_count_only<4)):
                                student_status="FORCED_TO_QUIT"
                                status_reason = "Diploma: 12 terms, <20 courses or <4 projects."
                             if ((diploma_started+11)<=current_term_order) and ((potential_course_count_only>=20) or (potential_project_count_only>=4) and both_diploma_max_term_order =="NC" and degree_started!="N/A"):
                                student_status="FORCED_TO_QUIT"
                                status_reason = "Diploma not completed – 12 terms."
                                
                                
                         if diploma_started>10:
                             print("Diploma 2")
                             if ((diploma_started+1)<=current_term_order) and ((potential_course_count_only<11) or (potential_project_count_only<1)):
                                  student_status="WARNING"
                                  status_reason = "Diploma: 2 terms, <11 courses or <1 project."
                                  print(status_reason)
                             if ((diploma_started+2)<=current_term_order) and ((potential_course_count_only<11) or (potential_project_count_only<1)):
                                  student_status="WARNING"
                                  status_reason = "Diploma: 3 terms, <11 courses or <1 project."
                                  print(status_reason)
                            
                             if ((diploma_started+4)<=current_term_order) and ((potential_course_count_only<14) or (potential_project_count_only<2)):     
                                 student_status="WARNING"
                                 status_reason = "Diploma: 5 terms, <14 courses or <2 projects."
                                 print(status_reason)
    
                             if ((diploma_started+4)<=current_term_order) and ((potential_course_count_only<10) ):
                                student_status="PROBATION"
                                status_reason = "Diploma: 5 terms, <10 courses."
                                print(status_reason)

                             if ((diploma_started+5)<=current_term_order) and ((potential_course_count_only<14) or (potential_project_count_only<2)):
                                  student_status="FORCED_TO_QUIT"
                                  status_reason = "Diploma: 6 terms, <14 courses or <2 projects."
                                  print(status_reason)
                             if ((diploma_started+7)<=current_term_order) and ((potential_course_count_only<17) or (potential_project_count_only<3)):
                                 student_status="WARNING"
                                 status_reason = "Diploma: 8 terms, <17 courses or <3 projects."
                             if ((diploma_started+8)<=current_term_order) and ((potential_course_count_only<17) or (potential_project_count_only<3)):
                                 student_status="FORCED_TO_QUIT"
                                 status_reason = "Diploma: 9 terms, <17 courses or <3 projects."
                             if ((diploma_started+10)<=current_term_order) and ((potential_course_count_only<20) or (potential_project_count_only<4)):
                                student_status="WARNING"
                                status_reason = "Diploma: 11 terms, <20 courses or <4 projects."
                             if ((diploma_started+11)<=current_term_order) and ((potential_course_count_only<20) or (potential_project_count_only<4)):
                                 student_status="FORCED_TO_QUIT"
                                 status_reason = "Diploma: 12 terms, <20 courses or <4 projects."
                             if ((diploma_started+11)<=current_term_order) and ((potential_course_count_only>=20) or (potential_project_count_only>=4) and both_diploma_max_term_order =="NC" and degree_started!="N/A"):
                                student_status="FORCED_TO_QUIT"
                                status_reason = "Diploma not completed  – 12 terms."
            

        
        if CURRENT_TERM_REGISTRATION_ENABLE == 1:  
            print("4 : ",student_status)
            if foundation_completed_term != "NC" and diploma_started == "N/A":
                print("KP")
                print("5 : ",student_status)
                print("potential_course_count_only : ",potential_course_count_only)
                print("term_started : ",term_started)
                if potential_course_count_only<8 and term_started!="N/A":
                    print("ksamy : ","test")
                    if term_started<11:
                        if ((term_started+6)<=current_term_order) and (potential_course_count_only<8):
                            student_status="WARNING"
                            status_reason = "7 terms in Foundation, courses < 8."
                        if ((term_started+7)<=current_term_order) and (potential_course_count_only>=4):
                            student_status="WARNING"
                            status_reason = "8 terms, courses >=4 but <8."
                        if ((term_started+7)<=current_term_order) and (potential_course_count_only<4):
                            student_status="PROBATION"
                            status_reason = "8 terms, courses < 4 – very slow progress."
                        if ((term_started+8)<=current_term_order) and (potential_course_count_only==8): 
                            student_status="WARNING"
                            status_reason = "9 terms, exactly 8 courses – borderline completion."
                        if ((term_started+8)<=current_term_order) and (potential_course_count_only<8):
                            student_status="FORCED_TO_QUIT"
                            status_reason = "9 terms, Foundation incomplete with <8 courses."
                    if term_started>10:
                        if ((term_started+2)<=current_term_order) and (potential_course_count_only<3):
                             student_status="WARNING"
                             status_reason = "3 terms in new Foundation, courses < 3."
                        if ((term_started+3)<=current_term_order) and (potential_course_count_only==4):
                             student_status="WARNING"
                             status_reason = "4 terms, exactly 4 courses."
                        if ((term_started+3)<=current_term_order) and (potential_course_count_only<4):
                             student_status="FORCED_TO_QUIT"
                             status_reason = "4 terms, courses < 4."
                        if ((term_started+5)<=current_term_order) and (potential_course_count_only==6):
                             student_status="WARNING"
                             status_reason = "6 terms, exactly 6 courses."
                        if ((term_started+5)<=current_term_order) and (potential_course_count_only<6):
                             student_status="FORCED_TO_QUIT"
                             status_reason = "6 terms, <6 courses."
                        if ((term_started+8)<=current_term_order) and (potential_course_count_only==8):
                            student_status="WARNING"
                            status_reason = "9 terms, exactly 8 courses."
                        if ((term_started+8)<=current_term_order) and (potential_course_count_only<8):
                            student_status="FORCED_TO_QUIT"
                            status_reason = "9 terms, <8 courses – Foundation incomplete."
                            
            if degree_started == "N/A":              
                if both_diploma_max_term_order == "NC"  :
                    print("6 : ",student_status)
                    if potential_course_count_only>7 and potential_course_count_only<22 and diploma_started!="N/A" and diploma_started is not None:
                         print("7 : ",student_status)
                         if diploma_started<11:
                             print("8 : ",student_status)
                             if ((diploma_started+8)<=current_term_order) and (potential_course_count_only<12) and (potential_project_count_only<4):
                                 student_status="WARNING"
                                 status_reason = "Diploma: 9 terms, <12 courses or <4 projects."
                             if ((diploma_started+9)<=current_term_order) and (potential_course_count_only==12) and (potential_project_count_only<4):
                                student_status="WARNING"
                                status_reason = "Diploma: 10 terms, only 12 courses but <4 projects."
                             if ((diploma_started+9)<=current_term_order) and (potential_course_count_only<12) and (potential_project_count_only<4):
                                 student_status="PROBATION"
                                 status_reason = "Diploma: 10 terms, <12 courses & <4 projects."
                             if ((diploma_started+10)<=current_term_order) and (potential_course_count_only==16) and (potential_project_count_only<4):
                                student_status="WARNING"  
                                status_reason = "Diploma: 11 terms, 16 courses but <4 projects."
                             if ((diploma_started+10)<=current_term_order) and (potential_course_count_only<16) and (potential_project_count_only<4):
                                student_status="PROBATION"
                                status_reason = "Diploma: 11 terms, <16 courses & <4 projects."
                             if ((diploma_started+11)<=current_term_order) and ((potential_course_count_only==20) or (potential_project_count_only==4)):
                               student_status="WARNING"
                               status_reason = "Diploma: 12 terms, 20 courses or 4 projects – borderline."
                             if ((diploma_started+11)<=current_term_order) and ((potential_course_count_only<20) or (potential_project_count_only<4)):
                                student_status="FORCED_TO_QUIT"
                                status_reason = "Diploma: 12 terms, <20 courses or <4 projects."
                                
                                
                                
                         if diploma_started>10:
                             print("9 : ",student_status)
                             if ((diploma_started+1)<=current_term_order) and ((potential_course_count_only<11) or (potential_project_count_only<1)):
                                  student_status="WARNING"
                                  status_reason = "Diploma: 2 terms, <11 courses or <1 project."
                             if ((diploma_started+2)<=current_term_order) and ((potential_course_count_only<11) or (potential_project_count_only<1)):
                                  student_status="WARNING"
                                  status_reason = "Diploma: 3 terms, <11 courses or <1 project."
                             if ((diploma_started+4)<=current_term_order) and ((potential_course_count_only<14) or (potential_project_count_only<2)):     
                                 student_status="WARNING"
                                 status_reason = "Diploma: 5 terms, <14 courses or <2 projects."
                             if ((diploma_started+5)<=current_term_order) and ((potential_course_count_only==14) and (potential_project_count_only==2)):
                                 student_status="WARNING"
                                 status_reason = "Diploma: 6 terms, only 14 courses or only 2 projects."
                             if ((diploma_started+5)<=current_term_order) and ((potential_course_count_only<14) or (potential_project_count_only<2)):
                                  student_status="FORCED_TO_QUIT" 
                                  status_reason = "Diploma: 6 terms, <14 courses or <2 projects."
                             if ((diploma_started+7)<=current_term_order) and ((potential_course_count_only<17) or (potential_project_count_only<3)):
                                 student_status="WARNING"   
                                 status_reason = "Diploma: 8 terms, <17 courses or <3 projects."
                             if ((diploma_started+8)<=current_term_order) and ((potential_course_count_only==17) or (potential_project_count_only==3)):
                                student_status="WARNING"
                                status_reason = "Diploma: 9 terms, exactly 17 courses or 3 projects."
                             if ((diploma_started+8)<=current_term_order) and ((potential_course_count_only<17) or (potential_project_count_only<3)):
                                 student_status="FORCED_TO_QUIT"
                                 status_reason = "Diploma: 9 terms, <17 courses or <3 projects."
                             if ((diploma_started+10)<=current_term_order) and ((potential_course_count_only<20) or (potential_project_count_only<4)):
                                student_status="WARNING"
                                status_reason = "Diploma: 11 terms, <20 courses or <4 projects."
                             if ((diploma_started+11)<=current_term_order) and ((potential_course_count_only==20) or (potential_project_count_only==4)):
                                student_status="WARNING"
                                status_reason = "Diploma: 12 terms, borderline completion."
                             if ((diploma_started+11)<=current_term_order) and ((potential_course_count_only<20) or (potential_project_count_only<4)):
                                 student_status="FORCED_TO_QUIT"
                                 status_reason = "Diploma: 12 terms, <20 courses or <4 projects."

                         
                    
        
        # print("10 : ",student_status)
        if term_started=="N/A" and (int(get_term_order_code(qualifier_valid_upto_term) if qualifier_valid_upto_term else "N/A") < current_term_order):
          term_started="Qualifier Expired"
        elif term_started=="N/A" :
          term_started="Not Started"
        print(student_status)

        # Compute completed terms
        dp_completed_term = get_term_order_code(dp_max_term_order) if dp_max_term_order else "NC"
        ds_completed_term = get_term_order_code(ds_max_term_order) if ds_max_term_order else "NC"
        both_completed_term = get_term_order_code(both_diploma_max_term_order) if both_diploma_max_term_order else "NC"

        # If DS term is completed, clear missing fields
        # if ds_completed_term != "N/A":
        #     ds_missing_courses = ""
        #     ds_missing_project = ""

        student_status = db_student_status if db_student_status in {"DEBARRED", "EXITED", "ALUMNI"} else student_status

        output_data.append({
            "Email": email_address,
            "student_email":student_data.get('student_email', ''),
            "roll_number":student_data.get('roll_number', ''),
            "batch_number": (student_data.get('roll_number') or '')[:4],
            "current_level":student_data.get('current_level', 'N/A'),
            "full_name": student_data.get('full_name', 'N/A'),
            "dob": student_data.get('dob', 'N/A'),
            "mobile": student_data.get('mobile', 'N/A'),
            "gender": student_data.get('gender', 'N/A'),
            "age": student_data.get('age', 'N/A'),
            "applying_level": applying_level,
            "Type_of_Student": type_of_student,
            "Yr_of_passing": yr_of_passing,
            "category": student_data.get('category', 'N/A'),
            "family_income": student_data.get('family_income', 'N/A'),
            "student_status": student_status,
            "db_student_status":db_student_status,
            "status_reason ":status_reason,
            "Qualifier_Passed_Term": passed_term,
            "attempt1_attempt2": attempt1_attempt2,
            "qualifier_valid_upto_term":qualifier_valid_upto_term, 
            "cgpa":cgpa, 
            "Term_Started": get_term_order_code(term_started) if term_started else "N/A",
            "foundation_missing_courses": ','.join(foundation_missing_courses), 
            "foundation_completed_term": get_term_order_code(foundation_max_term_order) if foundation_max_term_order else "NC",
            "Diploma_Started": get_term_order_code(diploma_started) if diploma_started else "N/A",
            
            "dp_completed_term": get_term_order_code(dp_max_term_order) if dp_max_term_order else "NC",
            "ds_completed_term": get_term_order_code(ds_max_term_order) if ds_max_term_order else "NC",
            "both_completed_term": get_term_order_code(both_diploma_max_term_order) if both_diploma_max_term_order else "NC",
            
            
            "dp_missing_courses": ','.join([c for c in dp_missing_courses if c in dp_course_only]), 
            "dp_missing_project": ','.join([c for c in dp_missing_courses if c in dp_project_only]), 

            "ds_missing_courses": ','.join([c for c in ds_missing_courses if c in ds_course_only]) if ds_max_term_order == "N/A" else "",
            "ds_missing_project": ','.join([c for c in ds_missing_courses if c in ds_project_only]) if ds_max_term_order == "N/A" else "",

            "both_diploma_missing_courses": concate_str(','.join([c for c in dp_missing_courses if c in dp_course_only]),','.join([c for c in ds_missing_courses if c in ds_course_only]) if ds_max_term_order == "N/A" else ""),
            "both_diploma_missing_project": concate_str(','.join([c for c in dp_missing_courses if c in dp_project_only]),','.join([c for c in ds_missing_courses if c in ds_project_only]) if ds_max_term_order == "N/A" else ""),

            # "ds_missing_courses": ','.join([c for c in ds_missing_courses if c in ds_course_only]), 
            # "ds_missing_project": ','.join([c for c in ds_missing_courses if c in ds_project_only]), 

            # "ds_missing_courses": ','.join([c for c in ensure_list(ds_missing_courses) if c in ensure_list(ds_course_only)]) if ds_missing_courses else "",
            # "ds_missing_project": ','.join([c for c in ensure_list(ds_missing_courses) if c in ensure_list(ds_project_only)]) if ds_missing_project else "",

           
            # "both_diploma_missing_courses": ','.join([c for c in both_diploma_missing_courses if c in diploma_course_only]), 
            # "both_diploma_missing_project": ','.join([c for c in both_diploma_missing_courses if c in diploma_project_only]), 
           
            "Degree_started": get_term_order_code(degree_started) if degree_started else "N/A",
            "bsc_completed_term": sd_results.get(email_address, {}).get('BSC_CERTIFICATE', "NC"),
            "bs_completed_term": sd_results.get(email_address, {}).get('BS_CERTIFICATE', "NC"),
            "Passed_Course_Count": passed_course_count,
            "city":student_data.get('city', 'N/A'),
            "state":student_data.get('state', 'N/A'),
            "country":student_data.get('country', 'N/A'),
            "registered_cp_count": registered_cp_count,
            "current_term_status": current_term_status,
            **dict(zip(term_columns, term_info))
        })
        # print(output_data)
table1 = []
table2 = []

for record in output_data:  # record is a dictionary
    email_address = record.get("Email", "")
    
    # 1. Extract only term columns + Email
    term_info_dict = {k: record[k] for k in term_columns if k in record}
    term_info_dict["Email"] = email_address

    # 2. Extract everything else except term columns
    non_term_dict = {k: v for k, v in record.items() if k not in term_columns}

    # Append to respective tables
    table1.append(non_term_dict)
    table2.append(term_info_dict)

# Save to CSVs
df1 = pd.DataFrame(table1)
df2 = pd.DataFrame(table2)

df1.to_csv("student_info.csv", index=False)
df2.to_csv("term_info.csv", index=False)
