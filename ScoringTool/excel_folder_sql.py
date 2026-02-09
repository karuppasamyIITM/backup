# -*- coding: utf-8 -*-
"""
Created on Fri Sep  8 02:17:45 2023

@author: karup
"""
import os
import mysql.connector
import csv
import pandas as pd
import winsound
mydb = mysql.connector.connect(
  host="localhost",
  user="root",
  password="",
  database="test"
)
mycursor = mydb.cursor(dictionary=True)
    
    
def searchFiles(dirpath):
    pwdpath = os.path.dirname(os.path.realpath(__file__))
    print("running path : %s" %pwdpath )
    if os.access(dirpath, os.R_OK):
        print("Path %s validation OK \n" %dirpath)
        listfiles = os.listdir(dirpath)
        for f in listfiles:
            fullfile = os.path.join(dirpath, f)
            print(fullfile)
            df=pd.read_excel(fullfile)
            
            for row in df.index:
                #LBA
              sql = "INSERT INTO final_response_row_wise(`Hall Ticket Number`, `Question ID`, `Selected Option ID/Value`,`Result`, `Score`) VALUES (%s,%s,%s,%s,%s)"
              val = (str(df['RollNumber'][row]),str(df['Question ID'][row]),str(df['Selected Option ID/Value'][row]),str(df['Result'][row]),str(df['Score'][row])) 
              mydb.commit()
              mycursor.execute(sql, val)
    
if __name__ == "__main__":
    searchFiles('C:/ksams/API/ScoringTool/Sheet/ToSql/')
    


