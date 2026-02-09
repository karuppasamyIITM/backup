import os
import pandas as pd
import glob
import warnings
import time
from tqdm import tqdm  # For progress tracking

warnings.filterwarnings("ignore")

# Input Configuration
qpConfigFile = "qp_config - DQ1.xlsx" 
outputFolderPath = r"C:\ksams\API\ScoringTool\Sheet"

# Ensure output directories exist
os.makedirs(outputFolderPath, exist_ok=True)
evalSheetPath = os.path.join(outputFolderPath, "EvaluationSheet")
finalScorePath = os.path.join(outputFolderPath, "CandScoreSheet")
os.makedirs(evalSheetPath, exist_ok=True)
os.makedirs(finalScorePath, exist_ok=True)

# Load configuration sheets
qpConfigPath = os.path.join(outputFolderPath, qpConfigFile)
qpSet = pd.read_excel(qpConfigPath, sheet_name="QPset")
# qpSeqFull = pd.read_excel(qpConfigPath, sheet_name="qpSeq")#2025-11-23
sectionDetailsFull = pd.read_excel(qpConfigPath, sheet_name="sectionDetails")
courseDetailsFull = pd.read_excel(qpConfigPath, sheet_name="courseDetails")
# qpType = pd.read_excel(qpConfigPath, sheet_name="QpType")#2025-11-23
# qpType["Question ID"] = qpType["Question ID"].astype(str)#2025-11-23

candScore = pd.DataFrame()
eval_rollno_qids = []

start_time = time.time()  # Track start time

# Module 1: Generate Evaluation Sheets
for _, row in tqdm(qpSet.iterrows(), total=len(qpSet), desc="Processing QP Sets"):
    QPset = str(row["Set"])  # Ensure QPset is a string
    # maxQueNum = row["MaxQue"]
    
    # qpSeq = qpSeqFull[qpSeqFull["QP Set"] == QPset]#2025-11-23
    sectionDetails = sectionDetailsFull[sectionDetailsFull["QP Set"] == QPset]

    for _, course_row in tqdm(courseDetailsFull.iterrows(), total=len(courseDetailsFull), desc="Processing Courses"):
        #for _, course_row in courseDetailsFull.iterrows(): # tqdm updated
        rollnum = course_row["Roll number"]
        courses = course_row["Courses"].split(",")
        
        queIds = sectionDetails.loc[sectionDetails["Section Name"].isin(courses), "Question id"]
        eval_rollno_qids.append([rollnum, ",".join(queIds.astype(str))])
        
eval_df = pd.DataFrame(eval_rollno_qids, columns=["Eval_Roll_number", "Eval_Qpid"])

# Ensure the filename is correctly formatted
eval_file = os.path.join(evalSheetPath, f"evaluate_{QPset}.xlsx")
with pd.ExcelWriter(eval_file, engine="xlsxwriter") as writer:
    eval_df.to_excel(writer, sheet_name=f"evaluateQP_{QPset}", index=False)

print(f"Saved the evaluator for {QPset}")

# Module 2: Process Candidate Responses
response_files = glob.glob(f"C:/ksams/API/ScoringTool/Sheet/ResponseSheet/{QPset}.xlsx")

if not response_files:
    print(f"No response sheet found for QPset {QPset}")
else:
    for f in tqdm(response_files, desc="Processing Response Files"):#for f in response_files:# tqdm updated
        df = pd.read_excel(f, header=None)
        i = 0

        df.drop(df.head(1).index, inplace=True)  # Drop first row

        while i < df.shape[0]:
            # tqdm.write(f"Processing chunk at index {i}")  # tqdm Debug output-newly added

            temp = df.head(7).fillna(method="ffill")  # Process first 7 rows
            baseDetail = temp.iloc[2, 1]
            que = temp.iloc[:, -(df.shape[1] - 15) :].reset_index()
            df.drop(df.head(7).index, inplace=True)

            que = que.transpose()
            que["RollNumber"] = baseDetail
            que.drop(que.head(1).index, inplace=True)

            candScore = pd.concat([candScore, que], ignore_index=False)

        # Reorder columns
        cols = list(candScore.columns)
        cols = [cols[-1]] + cols[:-1]
        candScore = candScore[cols]

        # Rename columns
        candScore = candScore.rename(
            columns={
                0: "Question ID",
                1: "Question Type",
                2: "Result",
                3: "Score",
                4: "Option ID Sequence",
                5: "Selected Option ID/Value",
                6: "Correct Option ID/Value",
                7: "QPMarks"
                
            }
        )
        
        # Merge with QP type
        # candScore = candScore.merge(qpType, how="left", on="Question ID")#2025-11-23
        # candScore = candScore.rename(columns={"Marks": "QPMarks"})

# Debugging - Print column names
# print("Candidate Score Columns:", candScore.columns)

# Module 3: Filter Candidate Scores Based on Evaluation Sheet
eval_df = pd.DataFrame(eval_rollno_qids, columns=["Eval_Roll_number", "Eval_Qpid"])

# Ensure filtering only works when data is available
if not candScore.empty:    
    # Ensure columns are string type for correct matching
    eval_df["Eval_Roll_number"] = eval_df["Eval_Roll_number"].astype(str)
    eval_df["Eval_Qpid"] = eval_df["Eval_Qpid"].astype(str)
    
    # Explode Eval_Qpid (comma-separated values)
    eval_df_exp = eval_df.assign(Eval_Qpid=eval_df["Eval_Qpid"].str.split(",")).explode("Eval_Qpid")
    
    # Merge with candScore on RollNumber and Question ID
    candScore = candScore.astype({"RollNumber": str, "Question ID": str})
    candScore = candScore.merge(
        eval_df_exp,
        left_on=["RollNumber", "Question ID"],
        right_on=["Eval_Roll_number", "Eval_Qpid"],
        how="inner"
    )

    # Save Candidate Scores
    candScore = candScore[["RollNumber", "Question ID", "Result", "Score", "Selected Option ID/Value"]]
    max_rows = 1_048_576  # Excel row limit
    for i, start in enumerate(tqdm(range(0, len(candScore), max_rows), desc="Saving Final Scores")):
        end = start + max_rows
        filename = os.path.join(finalScorePath, f"FinalScore_{QPset}_part{i+1}.xlsx")
        candScore.iloc[start:end].to_excel(filename, index=False)

    print(f"Final scores saved for {QPset}")

else:
    print("No candidate scores to save.")

# Execution time calculation
end_time = time.time()
elapsed_time = end_time - start_time
print(f"Execution completed in {elapsed_time:.2f} seconds.")
