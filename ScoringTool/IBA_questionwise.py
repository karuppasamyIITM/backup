# -*- coding: utf-8 -*-
"""
Created on Tue Nov 22 17:17:37 2022

@author: HP
"""
import pandas as pd
import glob
import os
input_folder="C:\ksams\API\ScoringTool\Sheet\IBA/"
# Consolidate question-wise reports
dfs = []
###Path of folder that contains the question-wise response csvs
flds = glob.glob(r"C:\ksams\API\ScoringTool\Sheet\IBA/*", recursive=True)
##############################################################################
#CSV
##############################################################################
# if not flds:
#     print("No folders found in the specified path.")

# for fd in flds:
#     print(f"Processing folder: {fd}")
#     fl = glob.glob(os.path.join(fd, "QuestionWiseReport*.csv"))
#     if not fl:
#         print(f"No 'QuestionWiseReport' CSV files found in folder: {fd}")
#         continue
    
#     print(f"Found file: {fl[0]}")
#     try:
#         df = pd.read_csv(fl[0])
#         dfs.append(df)
#     except Exception as e:
#         print(f"Error reading {fl[0]}: {e}")

# if not dfs:
#     raise ValueError("No DataFrames to concatenate")

# overall_qw = pd.concat(dfs)
# overall_qw.to_excel(r"C:\ksams\API\ScoringTool\Sheet\IBA/QuestionWiseOverall_AN.xlsx", index=False)

# # 
# # =============================================================================


import glob


# dfs = []

# flds = glob.glob(r"C:\ksams\API\ScoringTool\Sheet\IBA\*", recursive=True)

# if not flds:
#     print("No folders found in the specified path.")

# for fd in flds:
#     print(f"Processing folder: {fd}")

#     # Match both CSV and Excel
#     fl = glob.glob(os.path.join(fd, "QuestionWiseReport*.csv")) + \
#          glob.glob(os.path.join(fd, "QuestionWiseReport*.xlsx"))

#     if not fl:
#         print(f"No 'QuestionWiseReport' file found in folder: {fd}")
#         continue

#     file_path = fl[0]
#     print(f"Found file: {file_path}")

#     try:
#         if file_path.lower().endswith(".csv"):
#             df = pd.read_csv(file_path)
#         else:
#             df = pd.read_excel(file_path)  # Excel support added

#         dfs.append(df)

#     except Exception as e:
#         print(f"Error reading {file_path}: {e}")

# if not dfs:
#     raise ValueError("No DataFrames to concatenate")

# overall_qw = pd.concat(dfs, ignore_index=True)

# overall_qw.to_excel(
#     r"C:\ksams\API\ScoringTool\Sheet\IBA\QuestionWiseOverall_FN.xlsx",
#     index=False
# )



# AFTER RUNNING THE ABOVE CODE, COMMENT IT AND RUN THE BELOW CODE NEXT
# OUTPUT OF ABOVE CODE BLOCK TO BE USED AS df_path FOR BELOW
# # =============================================================================
usecols = ["Login ID", "Question ID", "Question Type", "Option Sequence", "Selected Option Id", "Response Text", "Obtained Marks", "Answer Status"]
converters = {"Question ID": str}
df_path = input_folder+"QuestionWiseOverall_FN.xlsx"
df = pd.read_excel(df_path,usecols=["Login ID","Question Paper Name","Question ID","Question Type","Option Sequence","Selected Option Id","Response Text","Obtained Marks","Answer Status"],converters={"Question ID":str})

qpid_path = "C:/Users/karup/Downloads/qp.csv"


qpids = pd.read_csv(qpid_path,converters={'qpid':str})
qpids.drop_duplicates(keep='first',inplace=True)

qpids['QP Set'] = qpids['courseid'].str[-3:].str.upper()
qpids['course_code'] = [c[4:10] for c in qpids['Subject Code']]

    
df[['Question ID','Selected Option Id']] = df[['Question ID','Selected Option Id']].apply(lambda x:x.str.strip())

df['Option Sequence'] = df['Option Sequence'].str.replace(";",",",regex=True)
df['Selected Option Id'] = df['Selected Option Id'].str.replace("<COMMA>",",",regex=True)
df['Response Text'] = df['Response Text'].str.replace("<COMMA>",",",regex=True)

df2 = pd.merge(left=df,
                right=qpids[['qpid','QP Set','course_code']].drop_duplicates(keep='first'),
                how='inner',
                left_on='Question ID',
                right_on='qpid')


df2.loc[df2['Answer Status']=="Correct",'Result'] = "C"
df2.loc[df2['Answer Status']=="Not Evaluated",'Result'] = "C"
df2.loc[df2['Answer Status']=="Incorrect",'Result'] = "W"
df2.loc[(df2['Answer Status']=="Unanswered")|(df2['Answer Status']=="Marked For Review"),'Result'] = "U"

df2.loc[df2['Question Type']=="SA",'Selected Option Id'] = df2['Response Text']



final = df2.copy()

final.to_excel(input_folder+"QuestionWiseOverall.xlsx",index=False)


# =============================================================================

