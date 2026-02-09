# -*- coding: utf-8 -*-
"""
Created on Sun Jan 21 17:22:02 2024

@author: karup
"""

import pandas as pd
import json
import requests
import yaml

url = "C:/Users/karup/Downloads/OnlineDegree RazorPay Sync - current (1).csv"
csv = pd.read_csv(url)
# print(csv)
# exit
config = yaml.safe_load(open('C:/ksams/API/Learning/PodInternalApp/config.yaml'))
for x in range(len(csv)):
    payment_id=csv.loc[x,'ID']
    data  = json.loads(csv.loc[x,'notes'])
    
    print(payment_id)
    try:
        csv.loc[x,'payment_status']="captured"#csv.loc[x,'payment_status']
        if status=="captured":
            app_name = data['app_name']
            if app_name=="online-degree-app":
                baseurl=config['DS_URL']
                apikey=config['DS_API_KEY']
            elif app_name=="diploma-app-327005":
                baseurl=config['DAD_URL']
                apikey=config['DAD_API_KEY']
            elif app_name=="es-app-project":
                baseurl=config['ES_URL']
                apikey=config['ES_API_KEY']
            # print(app_name)
            account_id = data['user_account']
            application_id = data['application_number']
            email = data['email']
            payment_id=payment_id    
            comment="Updated by K via rasorpay sync."
            order_status="paid"
            payment_status="captured"
        
        
            url="/admin-api/application/details"  
            fullurl=fullurl=baseurl+url
            # print(fullurl)
            payload = "{\n\t\"meta\": {\n\t},\n\t\"data\": {\n     \"account_id\":  \""+str(account_id)+"\",\n\t\t\"application_id\":\""+str(application_id)+"\"\n\t\n\t}\n}"
            headers = {
                  "Content-Type": "application/json",
                  "x-api-key": apikey
              }
            response = requests.request("POST", fullurl, data=payload, headers=headers)
            data  = response.json()	
            # print(data)
            application_status = data['data']['application']['application_status']
            # print (application_status)
            application_type=data['data']['application']['application_type']
            previous_application_id = data['data']['application']['previous_application_id']
            
            if application_status=="DRAFT" or  application_status=="CLOSE_ABANDONED" :
                if (previous_application_id == 0 or previous_application_id is None) and application_type == "QUALIFIER":
                    print("PAYMENT DONE "  +  email)
                    fullurl=baseurl+"/admin-api/application/payment-done"
                else: 
                    print("SUBMIT "  +  email)
                    fullurl=baseurl+"/admin-api/application/submit"
                    
                payload = "{\n\t\"meta\": {\n\t\t\"timestamp\": \"\"\n\t},\n\t\"data\": {\n\t\t\"account_id\": \""+str(account_id)+"\",\n\t\t\"application_id\": \""+str(application_id)+"\",\n\t\t\"force\":1\n\t}\n}"
                headers = {
                      "Content-Type": "application/json",
                      "x-api-key": apikey
                  }
                response = requests.request("POST", fullurl, data=payload, headers=headers)
                r  = response.json()
               # print(r)  
                # PAYMENT CAPUTURED
                fullurl=baseurl+"/admin-api/order-payment/update"
                payload = "{\n\t\"meta\": {\n\t\t\"timestamp\": \"\"\n\t},\n\t\"data\": {\n\t\t\"account_id\": \""+str(account_id)+"\",\n\t\t\"application_id\": \""+str(application_id)+"\",\n\t\t\"payment_id\": \""+str(payment_id)+"\",\n\t\t\"comment\": \""+str(comment)+"\",\n\t\t\"order_status\" :\""+str(order_status)+"\",\n\t\t\"payment_status\":\""+str(payment_status)+"\"\n\t}\n}"
                # print(payload)
                fullurl=baseurl+"/admin-api/order-payment/update"
                headers = {
                      "Content-Type": "application/json",
                      "x-api-key": apikey
                  }
                response = requests.request("POST", fullurl, data=payload, headers=headers)
                r  = response.json()
                # print(r)

    except KeyError:
      # Key is not present
        pass