import csv
import pandas as pd

import mysql.connector
mydb = mysql.connector.connect(
  host="localhost",
  user="root",
  password="",
  database="test"
)
mycursor = mydb.cursor(dictionary=True)

df=pd.read_excel("C:/ksams/API/ScoringTool/Sheet/IBA/QuestionWiseOverall.xlsx")
for row in df.index:
    
   #  LBA
    # sql = "INSERT INTO final_response_row_wise1(`Hall Ticket Number`, `Question Id`, `Selected Option ID/Value`,Result,Score) VALUES (%s,%s,%s,%s,%s)"
    # val = (str(df['RollNumber'][row]),str(df['Question ID'][row]),str(df['Selected Option ID/Value'][row]),str(df['Result'][row]),str(df['Score'][row])) 
    # IBA
    sql = "INSERT INTO final_response_row_wise(`Hall Ticket Number`, `Question Id`, `Selected Option ID/Value`,Result,Score) VALUES (%s,%s,%s,%s,%s)"
    val = (str(df['Login ID'][row]),str(df['Question ID'][row]),str(df['Selected Option Id'][row]),str(df['Result'][row]),str(df['Obtained Marks'][row])) 
   
    print(sql)
    print(val)
   # exit
   # sql = "INSERT INTO test(`RollNumber`, `Question ID`, `Selected Option ID/Value`) VALUES (%s,%s,%s)"
   # val = (str(df['Login ID'][row]),str(df['Question ID'][row]),str(df['Selected Option Id'][row])) 
    mycursor.execute(sql, val)
    mydb.commit()



  # 
