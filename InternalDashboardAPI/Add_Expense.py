import requests
import pandas as pd
import json

csv=pd.read_csv(input("Enter the Input File path : "))
url = "https://internalapp.nptel.ac.in/POD/API/Add_Data.php"
for i in csv.index:
    #Parameters
    
    project_expense = (csv.at[i, "project_no"])
    term = (csv.at[i, "term"]).upper()
    tapal_date = (csv.at[i, "tapal_date"])
    bill_date = (csv.at[i, "bill_date"])
    po_no = (csv.at[i, "po_no"])
    bill_no = (csv.at[i, "bill_no"]).upper()
    main_heads = (csv.at[i, "main_heads"]).upper()
    expenditure_head = (csv.at[i, "expenditure_head"]).upper()
    vendor_name = (csv.at[i, "vendor_name"]).upper()
    amount = str(csv.at[i, "amount"])
    mode_of_payment = (csv.at[i, "mode_of_payment"]).upper()
    description = (csv.at[i, "description"])
    scanned_links = (csv.at[i, "scanned_links"]) 
    remarks = (csv.at[i, "remarks"])
    attachement = (csv.at[i, "attachement"])
    commitment_no = (csv.at[i, "commitment_no"])
    utr_no = (csv.at[i, "utr_no"])
    utr_date = (csv.at[i, "utr_date"])
    sources=input("Enter the program ID : ")
    created_by="6237122"
    querystring = {"project_expense":""+str(project_expense)+"","tapal_date":""+str(tapal_date)+"","po_no":""+str(po_no)+"","bill_date":""+str(bill_date)+"","bill_no":""+str(bill_no)+"","main_heads":""+str(main_heads)+"","expenditure_head":""+str(expenditure_head)+"","vendor_name":""+str(vendor_name)+"","amount":""+str(amount)+"","mode_of_payment":""+str(mode_of_payment)+"","description":""+str(description)+"","scanned_links":""+str(scanned_links)+"","remarks":""+str(remarks)+"","attachement":""+str(attachement)+"","utr_no":""+str(utr_no)+"","utr_date":""+str(utr_date)+"","commitment_no":""+str(commitment_no)+"","term":""+str(term)+"","sources":""+str(sources)+"","created_by":""+str(created_by)+""}
   # print(querystring)
    headers = {
        'cache-control': "no-cache"
    }
    response = requests.request("GET", url, headers=headers, params=querystring)
    print(response.text)
