#File : POD Score Normalization
#input : Raw Score from Scoring tool
#output :Normalisaed score

import pandas as pd
import numpy as np
import math
#Input and Output Configuration
inputFolderPath=""

outputFolderPath="C:/ksams/API/ScoringTool/Sheet/Normalize/"
QPNames=["DB1","ID3"]
Subject=subjectCode="MS4001" 
#Subject="CS2003"
inputFile="C:/ksams/API/ScoringTool/Sheet/Normalize/pod_score.csv" # input file per course
outputFile=subjectCode #output file per course

#Module.1 Find the average of each QP and find the largest Avg among them
rawScore=pd.read_csv(inputFolderPath+inputFile)
rawScore=rawScore[rawScore["Subject_Code"]==subjectCode]


zeroScore=rawScore[rawScore["Total_score_out_of_100"]==0]
rawScore=rawScore[rawScore["Total_score_out_of_100"]>0]
zeroQP1=zeroScore[zeroScore["QP_type"]==QPNames[0]]
zeroQp1Size=len(zeroQP1["QP_type"].to_list())
zeroQP2=zeroScore[zeroScore["QP_type"]==QPNames[1]]
zeroQp2Size=len(zeroQP2["QP_type"].to_list())


qp1Avg=rawScore[rawScore["QP_type"]==QPNames[0]]["Total_score_out_of_100"].mean()
qp1Std=rawScore[rawScore["QP_type"]==QPNames[0]]["Total_score_out_of_100"].std()
qp2Avg=rawScore[rawScore["QP_type"]==QPNames[1]]["Total_score_out_of_100"].mean()
qp2Std=rawScore[rawScore["QP_type"]==QPNames[1]]["Total_score_out_of_100"].std()
if(qp1Avg>=qp2Avg):
    avg=qp1Avg
    dev=qp1Std
    qpSel=QPNames[0]
else:
    avg=qp2Avg
    dev=qp2Std
    qpSel=QPNames[1]

rawQp1=rawScore[rawScore["QP_type"]==QPNames[0]]

PresentQP1=len(rawQp1["QP_type"].to_list())+zeroQp1Size
less=len(rawQp1[rawQp1["Total_score_out_of_100"]<40]["Total_score_out_of_100"].to_list())+zeroQp1Size
more=len(rawQp1[rawQp1["Total_score_out_of_100"]>=40]["Total_score_out_of_100"].to_list())
passper=more/PresentQP1*100
qp1Result=pd.DataFrame([[Subject,QPNames[0],PresentQP1,less,more,passper,qp1Avg,qp1Std,qpSel,"Bef Normal"]],columns=["Subject","QP_Type","Present","<40",">=40","Pass percentage","Mean","StdDev","QP which has higher average","Status"])


qp2Result=pd.DataFrame(columns=["Subject","Present","<40",">=40","Pass percentage"])
rawQp2=rawScore[rawScore["QP_type"]==QPNames[1]]

PresentQP2=len(rawQp2["QP_type"].to_list())+zeroQp2Size
less=len(rawQp2[rawQp2["Total_score_out_of_100"]<40]["Total_score_out_of_100"].to_list())+zeroQp2Size
more=len(rawQp2[rawQp2["Total_score_out_of_100"]>=40]["Total_score_out_of_100"].to_list())

passper=more/PresentQP2*100
qp1Result=qp1Result.append(pd.DataFrame([[Subject,QPNames[1],PresentQP2,less,more,passper,qp2Avg,qp2Std,qpSel,"Bef Normal"]],columns=["Subject","QP_Type","Present","<40",">=40","Pass percentage","Mean","StdDev","QP which has higher average","Status"]))

#Module.2 Normalise Score
for x in rawScore.index:
    if(rawScore.at[x,"QP_type"]==QPNames[0]):
        rawScore.at[x,"Normalised"]=(dev/qp1Std)*(rawScore.at[x,"Total_score_out_of_100"]-qp1Avg)+avg
    else:
        rawScore.at[x,"Normalised"]=(dev/qp2Std)*(rawScore.at[x,"Total_score_out_of_100"]-qp2Avg)+avg
    rawScore.at[x,"Normalized(rounded off/ capped)"]=rawScore.at[x,"Normalised"]#round(rawScore.at[x,"Normalised"])
    if(rawScore.at[x,"Normalized(rounded off/ capped)"]<rawScore.at[x,"Total_score_out_of_100"]):
        rawScore.at[x,"Normalized(rounded off/ capped)"]=rawScore.at[x,"Total_score_out_of_100"]#round(rawScore.at[x,"Total_score_out_of_100"])

rawQp1=rawScore[rawScore["QP_type"]==QPNames[0]]

PresentQP1=len(rawQp1["QP_type"].to_list())+zeroQp1Size
less=len(rawQp1[rawQp1["Normalized(rounded off/ capped)"]<40]["Normalized(rounded off/ capped)"].to_list())+zeroQp1Size
more=len(rawQp1[rawQp1["Normalized(rounded off/ capped)"]>=40]["Normalized(rounded off/ capped)"].to_list())
passper=more/PresentQP1*100
qp1Avg=rawScore[rawScore["QP_type"]==QPNames[0]]["Normalized(rounded off/ capped)"].mean()
qp1Std=rawScore[rawScore["QP_type"]==QPNames[0]]["Normalized(rounded off/ capped)"].std()
qp1Result=qp1Result.append(pd.DataFrame([[Subject,QPNames[0],PresentQP1,less,more,passper,qp1Avg,qp1Std,qpSel,"Aft Normal"]],columns=["Subject","QP_Type","Present","<40",">=40","Pass percentage","Mean","StdDev","QP which has higher average","Status"]))

qp2Result=pd.DataFrame(columns=["Subject","Present","<40",">=40","Pass percentage"])
rawQp2=rawScore[rawScore["QP_type"]==QPNames[1]]

PresentQP2=len(rawQp2["QP_type"].to_list())+zeroQp2Size
less=len(rawQp2[rawQp2["Normalized(rounded off/ capped)"]<40]["Normalized(rounded off/ capped)"].to_list())+zeroQp2Size
more=len(rawQp2[rawQp2["Normalized(rounded off/ capped)"]>=40]["Normalized(rounded off/ capped)"].to_list())
passper=more/PresentQP2*100
qp2Avg=rawScore[rawScore["QP_type"]==QPNames[1]]["Normalized(rounded off/ capped)"].mean()
qp2Std=rawScore[rawScore["QP_type"]==QPNames[1]]["Normalized(rounded off/ capped)"].std()
qp1Result=qp1Result.append(pd.DataFrame([[Subject,QPNames[1],PresentQP2,less,more,passper,qp2Avg,qp2Std,qpSel,"Aft Normal"]],columns=["Subject","QP_Type","Present","<40",">=40","Pass percentage","Mean","StdDev","QP which has higher average","Status"]))


if(avg<60):
    diff=60-avg
    rawScore["NormalAcrossCourse"]=rawScore["Normalized(rounded off/ capped)"]+diff#round(rawScore["Normalized(rounded off/ capped)"]+diff)
    
else:
    rawScore["NormalAcrossCourse"]=rawScore["Normalized(rounded off/ capped)"]#round(rawScore["Normalized(rounded off/ capped)"])


rawScore.loc[rawScore["NormalAcrossCourse"]>=100,"NormalAcrossCourse"]=100                                         
rawScore.loc[rawScore["Normalized(rounded off/ capped)"]>=100,"Normalized(rounded off/ capped)"]=100                                         
rawQp1=rawScore[rawScore["QP_type"]==QPNames[0]]    
PresentQP1=len(rawQp1["QP_type"].to_list())+zeroQp1Size
less=len(rawQp1[rawQp1["NormalAcrossCourse"]<40]["NormalAcrossCourse"].to_list())+zeroQp1Size
more=len(rawQp1[rawQp1["NormalAcrossCourse"]>=40]["NormalAcrossCourse"].to_list())
passper=more/PresentQP1*100
qp1Avg=rawScore[rawScore["QP_type"]==QPNames[0]]["NormalAcrossCourse"].mean()
qp1Std=rawScore[rawScore["QP_type"]==QPNames[0]]["NormalAcrossCourse"].std()
qp1Result=qp1Result.append(pd.DataFrame([[Subject,QPNames[0],PresentQP1,less,more,passper,qp1Avg,qp1Std,qpSel,"Aft NormalAcrossCourse"]],columns=["Subject","QP_Type","Present","<40",">=40","Pass percentage","Mean","StdDev","QP which has higher average","Status"]))

qp2Result=pd.DataFrame(columns=["Subject","Present","<40",">=40","Pass percentage"])
rawQp2=rawScore[rawScore["QP_type"]==QPNames[1]]
PresentQP2=len(rawQp2["QP_type"].to_list())+zeroQp2Size
less=len(rawQp2[rawQp2["NormalAcrossCourse"]<40]["NormalAcrossCourse"].to_list())+zeroQp2Size
more=len(rawQp2[rawQp2["NormalAcrossCourse"]>=40]["NormalAcrossCourse"].to_list())
passper=more/PresentQP2*100
qp2Avg=rawScore[rawScore["QP_type"]==QPNames[1]]["NormalAcrossCourse"].mean()
qp2Std=rawScore[rawScore["QP_type"]==QPNames[1]]["NormalAcrossCourse"].std()
qp1Result=qp1Result.append(pd.DataFrame([[Subject,QPNames[1],PresentQP2,less,more,passper,qp2Avg,qp2Std,qpSel,"Aft NormalAcrossCourse"]],columns=["Subject","QP_Type","Present","<40",">=40","Pass percentage","Mean","StdDev","QP which has higher average","Status"]))

zeroScore["NormalAcrossCourse"]=0
zeroScore["Normalized(rounded off/ capped)"]=0
zeroScore["Normalised"]=0

rawScore=rawScore.append(zeroScore)    

writer = pd.ExcelWriter(outputFolderPath+outputFile+'.xlsx', engine='xlsxwriter')
rawScore["ceiled"]=rawScore["Normalized(rounded off/ capped)"].apply(np.ceil)
rawScore.to_excel(writer,sheet_name="FinalScore") 
qp1Result.to_excel(writer,sheet_name="Summary") 
writer.save()