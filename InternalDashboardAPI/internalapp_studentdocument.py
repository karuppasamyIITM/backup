# -*- coding: utf-8 -*-
"""
Created on Mon Jul 15 10:46:34 2024

@author: karup
"""

# -*- coding: utf-8 -*-

import requests
import pandas as pd
import json

csv=pd.read_csv("C:/Users/karup/Downloads/Disciplinary_Action_Sample - Disciplinary_Action_Sample (1).csv")
url = "https://internalapp.nptel.ac.in/POD/API/AddInternalApi.php"
for i in csv.index:
    
    #Common Parameters
    program = (csv.at[i, "program"])#DS,DAD,ES
    
    apikey="Mjc4MTYzODQ4ODY3MzE3NTk0NjUzMDU="
    secretnumber=11514602551 #otp
    
    apitype="StudentDocuments" 
    if pd.isna((csv.at[i, "account_id"])) or (csv.at[i, "account_id"]) == '' or (csv.at[i, "account_id"]) == 0:
        account_id = '0'
    else:
        account_id = str((csv.at[i, "account_id"]))[:-1] 
        
    email = (csv.at[i, "student_email"])
    term_code = (csv.at[i, "term_code"])
    student_document_type = (csv.at[i, "student_document_type"])
    student_document_name = (csv.at[i, "student_document_name"])
    student_document_file_name = (csv.at[i, "student_document_file_name"])
    student_document_hosting_type = (csv.at[i, "student_document_hosting_type"])
    student_document_verification_hash = (csv.at[i, "student_document_verification_hash"])

    querystring = {"program":""+str(program)+"","apikey":""+str(apikey)+"","secretnumber":""+str(secretnumber)+"","apitype":""+str(apitype)+"","email":""+str(email)+"","term_code":""+str(term_code)+"","student_document_type":""+str(student_document_type)+"","student_document_name":""+str(student_document_name)+"","student_document_file_name":""+str(student_document_file_name)+"","student_document_hosting_type":""+str(student_document_hosting_type)+"","student_document_verification_hash":""+str(student_document_verification_hash)+""}
    
    # print(querystring)
    headers = {
        'cache-control': "no-cache"
    }
    response = requests.request("GET", url, headers=headers, params=querystring)
    print("Final URL:", response.url)
    print("HTTP Status Code:", response.status_code)
    print("Response:", response.text)
    exit()




import pandas as pd
import json
import requests


secretnumber = ""
apikey = ""

csv_url = ""
csv = pd.read_csv(csv_url)

apitype="StudentDocuments"
url = "https://internalapp.nptel.ac.in/POD/API/AddInternalApi2.php"


for x in range(len(csv)):
    try:      
        program = csv.loc[x, 'program']
        email = csv.loc[x, 'student_email']
        term_code = csv.loc[x, 'term_code']
        student_document_type = csv.loc[x, 'student_document_type']
        student_document_name = csv.loc[x, 'student_document_name']
        student_document_file_name = csv.loc[x, 'student_document_file_name'] 
        student_document_verification_hash = csv.loc[x, 'student_document_verification_hash']

        payload = {
            "program": csv.loc[x, 'program'],
            "apikey": apikey,
            "secretnumber": secretnumber,
            "apitype": apitype,
            "email": csv.loc[x, 'email'],
            "term_code": csv.loc[x, 'term_code'],
            "student_document_type": csv.loc[x, 'student_document_type'],
            "student_document_name": csv.loc[x, 'student_document_name'],
            "student_document_file_name": csv.loc[x, 'student_document_file_name'],
            "student_document_verification_hash": csv.loc[x, 'student_document_verification_hash']
        }

        headers = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache"
        }

        response = requests.post(url, headers=headers, json=payload)
        print(f"Status: {response.status_code}, Response: {response.text}")

    except (KeyError, json.JSONDecodeError):
        pass
    
    
    