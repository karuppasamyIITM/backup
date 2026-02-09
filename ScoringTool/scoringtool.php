<?php 
//QP MAPPER to PD 

UPDATE `qp` SET  `shift`=RIGHT(`Subject Code`,3);
SELECT `qpid`,`mark`,`shift` FROM `qp` ; //QP CONFIG

UPDATE st_login SET `reg`=upper(RIGHT( `courseid`,3))


//local to scoringtool
SELECT `Hall Ticket Number`, `Question Id`, `Result`, `Score`, `Selected Option ID/Value` FROM `final_response_row_wise` WHERE 1


// DELETE FROM `st_login` WHERE `reg` IN ('DF3','DF4','EF3','EF4','DD3','DD4','IM3','IM4')

// LOAD DATA LOCAL INFILE "/var/www/html/pod_scoring/DB/FinalScoreDP1.csv"  INTO TABLE test FIELDS TERMINATED BY '~'  IGNORE 1 ROWS; 
// LOAD DATA LOCAL INFILE "/var/www/html/pod_scoring/DB/FinalScoreDS1.csv"  INTO TABLE test FIELDS TERMINATED BY '~'  IGNORE 1 ROWS; 
// LOAD DATA LOCAL INFILE "/var/www/html/pod_scoring/DB/FinalScoreQD1.csv"  INTO TABLE test FIELDS TERMINATED BY '~'  IGNORE 1 ROWS; 
// LOAD DATA LOCAL INFILE "/var/www/html/pod_scoring/DB/FinalScoreQD1.csv"  INTO TABLE test FIELDS TERMINATED BY '~'  IGNORE 1 ROWS; 

SELECT  distinct `Hall Ticket Number`,email FROM `score_response` left join hallticket on hallticket.Roll_number=score_response.`Hall Ticket Number` WHERE email is null  


//DUMMY table to Original Table
// INSERT INTO `final_response_row_wise`(`Hall Ticket Number`,`Question Id`,`Option ID Sequence`,`Selected Option ID/Value`, `Result`,`Correct Option ID/Value`,`Score`,`Question Type`,`Mark`)SELECT `RollNumber`, `Question ID`, `Option ID Sequence`, `Selected Option ID/Value`, `Result`, `Correct Option ID/Value`, `Score`, `Question Type`, `QPMarks`FROM `test`;

//=======================================================================================================================================

STEP1:



INSERT ROW COUNT CHECK

//Course id ,`Option ID Sequence`and Shift Update
UPDATE    `final_response_row_wise` a, qp SET    a.`courseid` = qp.courseid,    a.`shift` = qp.`shift`,    a.Mark = qp.mark,    a.`Question Type`=qp.type,    a.`Option ID Sequence`=qp.option_id_sequence,    a.`Correct Option ID/Value`=qp.correct_option_id WHERE    a.`Question Id` = qp.qpid   ;

DELETE  FROM `final_response_row_wise` WHERE `Question Type` = 'COMPREHENSION' ;



//=================================================================================================================================
// NOT REQUIRED
//=================================================================================================================================
UPDATE `final_response_row_wise` SET `Result`="C",`Score`=Mark WHERE `Selected Option ID/Value`=`Correct Option ID/Value`;
UPDATE `final_response_row_wise` SET `Result`="U",`Score`=0,`Selected Option ID/Value`="--"  WHERE `Selected Option ID/Value`="";
update `final_response_row_wise` set `Selected Option ID/Value`="--" WHERE `Result` = 'U' AND `Selected Option ID/Value`="nan"; 


--- UPDATE `final_response_row_wise` SET `Result`="W",`Score`=0 WHERE `Selected Option ID/Value`<>`Correct Option ID/Value` AND  `Question Type` in ("MCQ","MSQ");
//=================================================================================================================================
// NOT REQUIRED
//=================================================================================================================================




STEP4:

//REMOVE DUPLICATE
SELECT 
    `Hall Ticket Number`,
    `Question Id`,
    COUNT(*) AS cnt
FROM final_response_row_wise
GROUP BY `Hall Ticket Number`, `Question Id`
HAVING cnt > 1;





DELETE t1 FROM final_response_row_wise t1
INNER JOIN final_response_row_wise t2 
WHERE 
    t1.id < t2.id AND 
    t1.`Hall Ticket Number` = t2.`Hall Ticket Number` and t1.`Question Id`=t2.`Question Id`;


DELETE FROM final_response_row_wise  
WHERE (`Hall Ticket Number`, courseid) IN (
    SELECT `Hall Ticket Number`, courseid
    FROM (
        SELECT `Hall Ticket Number`, courseid, COUNT(`Question Id`) AS tot, SUM(IF(`Result` = 'U', 1, 0)) AS unanswered  
        FROM final_response_row_wise  
        GROUP BY `Hall Ticket Number`, courseid  
        HAVING tot = unanswered
    ) AS subquery
);
 
//final_response_row_wise VS hallticket
SELECT
    DISTINCT final_response_row_wise.`Hall Ticket Number`,
    email 
FROM
    `final_response_row_wise`
left JOIN
    hallticket
ON
    hallticket.Roll_number = final_response_row_wise.`Hall Ticket Number` where email is null



STEP5://RUN PC MARK PHP CODE


STEP6:
SELECT COUNT(*) FROM `final_response_row_wise` WHERE `Question Type`='MSQ' and Result  IN('PC') AND Mark=0;

UPDATE `final_response_row_wise` set Result="C" WHERE Mark=score and Result!="U";
UPDATE `final_response_row_wise` set Result="W" WHERE Mark!=0 AND score=0 and Result="PC" AND `Question Type`='MSQ' ;



STEP7://RUN PC MARK PHP CODE cross checking

==========================================================================================================================================

//after QP mapping

UPDATE    `final_response_row_wise` a, qp SET    a.`courseid` = qp.courseid,    a.`shift` = qp.`shift`,    a.Mark = qp.mark,    a.`Question Type`=qp.type,    a.`Option ID Sequence`=qp.option_id_sequence,    a.`Correct Option ID/Value`=qp.correct_option_id WHERE    a.`Question Id` = qp.qpid   ;

SELECT DISTINCT `final_response_row_wise`.courseid  FROM `final_response_row_wise` left JOIN st_login ON st_login.courseid = final_response_row_wise.courseid where st_login.courseid is null;


SELECT DISTINCT courseid
FROM final_response_row_wise 
WHERE (
    NOT FIND_IN_SET(SUBSTRING_INDEX(`Selected Option ID/Value`, ',', 1), `Option ID Sequence`)
) 
AND `Question Type` != 'SA' 
AND Result <> 'U' and `Selected Option ID/Value`!="--"




//HALL TICKET VS final_response_row_wise
SELECT DISTINCT `final_response_row_wise`.`Hall Ticket Number`, email FROM `final_response_row_wise` left JOIN hallticket ON hallticket.Roll_number = final_response_row_wise.`Hall Ticket Number` where email is null


#TO SCORE RESPONSE TABLE
  INSERT INTO `score_response`( `Hall Ticket Number`, `shift`, `courseid`, `Raw_exam_score`, `Exam_score`, `partial_marking`, tcs_score_sheet, Exam_mark ) SELECT `Hall Ticket Number`, shift, courseid, SUM(`Score`) AS Raw_exam_score, SUM(`Score`) AS Exam_score, SUM( IF( `score_tool_partial_mark` IS NOT NULL, score_tool_partial_mark, 0 ) ) AS partial_marking, SUM( IF( `score_tool_partial_mark` IS NULL, Score, 0 ) ) AS tcs_score, SUM(`Mark`) AS Marks FROM `final_response_row_wise`  WHERE `courseid` IN ('25t3-hs1001et-ds1','25t3-dp1001et-dp1')  GROUP BY `Hall Ticket Number`, courseid;

  UPDATE `score_response` SET exam_score_100per=ROUND((Exam_score*100)/Exam_mark,2),`Raw_exam_score_100per`=exam_score_100per,`Total_score`=exam_score_100per WHERE `courseid` IN ('25t3-hs1001et-ds1','25t3-dp1001et-dp1') ;



//HALL TICKET VS SCORE RESPONSE
SELECT
    score_response.`Hall Ticket Number`,
    email 
FROM
    `score_response`
left JOIN
    hallticket
ON
    hallticket.Roll_number = score_response.`Hall Ticket Number` where email is null;

//score check
    SELECT `Hall Ticket Number`,upper(mid(courseid,6,6)) as course, concat(`Hall Ticket Number`,upper(mid(courseid,6,6))) as concate,sum(score) as score,SUM(Mark) AS total_mark FROM final_response_row_wise  GROUP BY `Hall Ticket Number`,courseid;

    
SELECT `Hall Ticket Number`,courseid,sum(score) as score,SUM(Mark) AS total_mark FROM final_response_row_wise  GROUP BY `Hall Ticket Number`,courseid 


//result split 
SELECT `Hall Ticket Number`,courseid,sum(score),SUM(Mark),COUNT(`Question Id`) AS tot,SUM(IF(`Result` = 'C', 1, 0)) AS correct ,SUM(IF(`Result` = 'PC' , 1, 0)) AS partial_correct,SUM(IF(`Result` = 'W', 1, 0)) AS wrong,SUM(IF(`Result` = 'U', 1, 0)) AS unanswered FROM final_response_row_wise  GROUP BY `Hall Ticket Number`,courseid;

//UNATTEMPT 
SELECT `Hall Ticket Number`,courseid,sum(score),SUM(Mark),COUNT(`Question Id`) AS tot,SUM(IF(`Result` = 'C', 1, 0)) AS correct ,SUM(IF(`Result` = 'PC' , 1, 0)) AS partial_correct,SUM(IF(`Result` = 'W', 1, 0)) AS wrong,SUM(IF(`Result` = 'U', 1, 0)) AS unanswered,SUM(IF(`Result` != 'U', 1, 0)) AS answered FROM final_response_row_wise WHERE `courseid` LIKE '24t3-ma1102q2-ef2' GROUP BY `Hall Ticket Number`,courseid

//FINAL SCORE FROM Scoring Tool
SELECT score_response.`Hall Ticket Number`,email,upper(mid(`courseid`,6,6)) as course,concat(email,upper(mid(`courseid`,6,6))),Total_score as Total_score_out_of_100,exam_mark  FROM `score_response`  join hallticket on hallticket.Roll_number=score_response.`Hall Ticket Number`

SELECT courseid,`Question Id` AS qpid,COUNT(`Question Id`) AS tot,SUM(IF(`Result` = 'C', 1, 0)) AS correct ,SUM(IF(`Result` = 'PC' AND Score>0, 1, 0)) AS partial_correct,SUM(IF(Score=0, 1, 0)) AS wrong,SUM(IF(`Result` = 'U', 1, 0)) AS unanswered FROM final_response_row_wise   GROUP BY courseid,qpid

//Final Result normalization
SELECT `Hall Ticket Number`,email,name,upper(mid(`courseid`,12,2)) as Exam,upper(mid(`courseid`,15,3)) as QP_type,upper(mid(`courseid`,6,6)) as Subject_Code,Raw_exam_score,partial_marking,Exam_score,Exam_mark,`Total_score` as Total_score_out_of_100 FROM `score_response`  join hallticket on hallticket.Roll_number=score_response.`Hall Ticket Number`

//QUALIFIER RESULT
SELECT score_response.`Hall Ticket Number`,email,upper(mid(`courseid`,6,6)) as course,concat(email,upper(mid(`courseid`,6,6))),Total_score as Total_score_out_of_100,exam_mark FROM `score_response` join hallticket on hallticket.Roll_number=score_response.`Hall Ticket Number` where `shift` in ('DS1','DQ1','EQ1','DP1')  



SELECT ht.Email,upper(mid(sc.courseid,6,6)) as courseid, concat( ht.Email,upper(mid(sc.courseid,6,6))), sc.Total_score FROM score_response as sc join hallticket as ht on ht.Roll_number=sc.`Hall Ticket Number` and courseid LIKE '%eq1'


SELECT
    `Hall Ticket Number`,
    email,
    NAME,
    score_response.courseid,
    UPPER(MID(score_response.`courseid`, 12, 2)) AS Exam,
    UPPER(MID(score_response.`courseid`, 15, 3)) AS QP_type,
    UPPER(MID(score_response.`courseid`, 6, 6)) AS Subject_Code,
    Raw_exam_score,
    partial_marking,
    Exam_score,
    Exam_mark,
    `Total_score` AS Total_score_out_of_100,signoff,normalized_score
FROM
    `score_response`
JOIN
    hallticket
ON
    hallticket.Roll_number = score_response.`Hall Ticket Number`
    JOIN
    st_login
ON
    st_login.courseid = score_response.courseid


where signoff=1 and UPPER(MID(score_response.`courseid`, 12, 2)) <>"QF"



gsutil ls  gs://online-degree-app-production-documents/TEST_RESPONSES/F3_2022/QUIZ2/

 
////IBA 
=CONCATENATE("INSERT INTO test(RollNumber, `Question ID`, `Selected Option ID/Value`, Result) VALUES ('",A2,"','",B2,"','",E2,"','",H2,"');")



UPDATE test a,qp  SET  a.`Option ID Sequence` =qp.option_id_sequence,a.`Correct Option ID/Value`=qp.correct_option_id,a.`Question Type`=qp.type,a.`QPMarks`=qp.mark where a.`Question Id`=qp.qpid;

UPDATE `test` SET `Score`=`QPMarks` where `Result`="C";



SELECT course_code,COUNT(*) FROM `t_score_calculation` WHERE Qz1 IS NULL AND `course_code` IN (SELECT `course_code` FROM `course_list`) GROUP BY course_code


t_score_running_script.php




 // AFTER THE SIGNEDOFF NEED ADD SOME NEW ENTRY(UC)
SELECT 
    iba.`Question Id`,
    iba.`Selected Option ID/Value`,
    iba.Score AS iba_score,
    lba.max_score AS lba_score
FROM 
    final_response_row_wise AS iba
LEFT JOIN (
    SELECT 
        `Question Id`,
        `Selected Option ID/Value`,
        MAX(Score) AS max_score
    FROM 
        final_response_row_wise
    GROUP BY 
        `Question Id`,
        `Selected Option ID/Value`
) AS lba
ON iba.`Question Id` = lba.`Question Id`
AND iba.`Selected Option ID/Value` = lba.`Selected Option ID/Value`
WHERE 
     iba.Score <> lba.max_score


UPDATE final_response_row_wise AS iba
JOIN (
    SELECT 
        `Question Id`,
        `Selected Option ID/Value`,
        MAX(Score) AS max_score
    FROM 
        final_response_row_wise
    GROUP BY 
        `Question Id`,
        `Selected Option ID/Value`
) AS lba
ON iba.`Question Id` = lba.`Question Id`
AND iba.`Selected Option ID/Value` = lba.`Selected Option ID/Value`
SET iba.Score = lba.max_score
WHERE iba.Score <> lba.max_score;


================================================================================


#########REPEAT_OPPE_ONLY
UPDATE
    t_score_calculation a,
    t_score_calculation_F2_2025 b
SET
    a.No_of_Assign_submission = b.No_of_Assign_submission,
    a.GAA = b.GAA,
    a.QUIZ1 = b.QUIZ1,
    a.QUIZ2 = b.QUIZ2,
    a.BPT = b.BPT,
    a.END_EXAM = b.END_EXAM,
        a.AVG_ACTIVITY = b.AVG_ACTIVITY,
    a.VMT = b.VMT,
    a.BPT = b.BPT,
    a.NPPE1 = b.NPPE1,
    a.NPPE2 = b.NPPE2,
    a.NPPE3 = b.NPPE3,
    a.GPA = b.GPA,
    a.GRPA = b.GRPA,
    a.COURSE_PROJECT = b.COURSE_PROJECT,
    a.COURSE_PROJECT_2 = b.COURSE_PROJECT_2,
    a.COURSE_PROJECT_3 = b.COURSE_PROJECT_3,
    a.LAB_SCORE = b.LAB_SCORE,
    a.LV = b.LV,
    a.LE = b.LE,
    a.BONUS = b.BONUS
WHERE
    (
        a.personal_email_id = b.Email OR a.personal_email_id = b.personal_email_id and a.Program=b.Program
    ) AND a.course_code = b.course_code AND a.type IN('REPEAT_OPPE_ONLY')



#########REPEAT_END_TERM_ONLY
UPDATE
    t_score_calculation a,
    t_score_calculation_F2_2025 b
SET
    a.No_of_Assign_submission = b.No_of_Assign_submission,
    a.GAA = b.GAA,
    a.QUIZ1 = b.QUIZ1,
    a.QUIZ2 = b.QUIZ2,
    a.BPT = b.BPT,
    a.PROGRAMMING_QUIZ_1 = b.PROGRAMMING_QUIZ_1,
    a.PROGRAMMING_QUIZ_2 = b.PROGRAMMING_QUIZ_2,
    a.OPPE_RESULT=b.OPPE_RESULT,
    a.AVG_ACTIVITY = b.AVG_ACTIVITY,
    a.VMT = b.VMT,
    a.BPT = b.BPT,
    a.NPPE1 = b.NPPE1,
    a.NPPE2 = b.NPPE2,
    a.NPPE3 = b.NPPE3,
    a.GPA = b.GPA,
    a.GRPA = b.GRPA,
    a.COURSE_PROJECT = b.COURSE_PROJECT,
    a.COURSE_PROJECT_2 = b.COURSE_PROJECT_2,
    a.COURSE_PROJECT_3 = b.COURSE_PROJECT_3,
    a.LAB_SCORE = b.LAB_SCORE,
    a.LV = b.LV,
    a.LE = b.LE,
    a.BONUS = b.BONUS
WHERE
    (
        a.personal_email_id = b.Email OR a.personal_email_id = b.personal_email_id and a.Program=b.Program
    ) AND a.course_code = b.course_code AND a.type IN('REPEAT_END_TERM_ONLY')




#########REPEAT_OPPE_AND_END_TERM_ONLY
UPDATE
    t_score_calculation a,
    t_score_calculation_F2_2025 b
SET
    a.No_of_Assign_submission = b.No_of_Assign_submission,
    a.GAA = b.GAA,
    a.QUIZ1 = b.QUIZ1,
    a.QUIZ2 = b.QUIZ2,
    a.BPT = b.BPT,
    a.AVG_ACTIVITY = b.AVG_ACTIVITY,
    a.VMT = b.VMT,
    a.BPT = b.BPT,
    a.NPPE1 = b.NPPE1,
    a.NPPE2 = b.NPPE2,
    a.NPPE3 = b.NPPE3,
    a.GPA = b.GPA,
    a.GRPA = b.GRPA,
    a.COURSE_PROJECT = b.COURSE_PROJECT,
    a.COURSE_PROJECT_2 = b.COURSE_PROJECT_2,
    a.COURSE_PROJECT_3 = b.COURSE_PROJECT_3,
    a.LAB_SCORE = b.LAB_SCORE,
    a.LV = b.LV,
    a.LE = b.LE,
    a.BONUS = b.BONUS
WHERE
    (
        a.personal_email_id = b.Email OR a.personal_email_id = b.personal_email_id and a.Program=b.Program
    ) AND a.course_code = b.course_code AND a.type IN('REPEAT_OPPE_AND_END_TERM_ONLY')




#########REPEAT_EXAM
UPDATE
    t_score_calculation a,
    t_score_calculation_F2_2025 b
SET
    a.No_of_Assign_submission = b.No_of_Assign_submission,
    a.GAA = b.GAA,
    a.BPT = b.BPT,
    a.AVG_ACTIVITY = b.AVG_ACTIVITY,
    a.VMT = b.VMT,
    a.BPT = b.BPT,
    a.NPPE1 = b.NPPE1,
    a.NPPE2 = b.NPPE2,
    a.NPPE3 = b.NPPE3,
    a.GPA = b.GPA,
    a.GRPA = b.GRPA,
    a.COURSE_PROJECT = b.COURSE_PROJECT,
    a.COURSE_PROJECT_2 = b.COURSE_PROJECT_2,
    a.COURSE_PROJECT_3 = b.COURSE_PROJECT_3,
    a.LAB_SCORE = b.LAB_SCORE,
    a.LV = b.LV,
    a.LE = b.LE,
    a.BONUS = b.BONUS
WHERE
    (
        a.personal_email_id = b.Email OR a.personal_email_id = b.personal_email_id and a.Program=b.Program
    ) AND a.course_code = b.course_code AND a.type IN('REPEAT_EXAM')



============================================================================================
SELECT
ac.email as personal_email,course_code AS Course_Code,test.test_code AS Test,
marks AS Marks


FROM
PRODUCTION_DATABASE.StudentMarks sm
JOIN
PRODUCTION_DATABASE.Account ac
ON
ac.__key__.id=sm.account.id
JOIN
PRODUCTION_DATABASE.Test test
ON
test.__key__.id=sm.test.id
JOIN
PRODUCTION_DATABASE.Term term
ON
term.__key__.id=sm.term.id
JOIN
PRODUCTION_DATABASE.Course cc
ON
cc.__key__.id=sm.course.id
WHERE
term.term_code="F2-2024"
AND test.test_code in ('END_EXAM')
AND (sm.pseudo_deleted=0 OR sm.pseudo_deleted is null) and course_code   IN ('CS1001',"CS1002","MA1001","MA1002","MA1003","MA1004","HS1001","HS1002") AND email in (select
ac.email
from
`PRODUCTION_DATABASE.Account` as ac
join
`PRODUCTION_DATABASE.Application` as ap
on
ap.account.id = ac.__key__.id
join
`PRODUCTION_DATABASE.Term` as term
on
ap.term.id = term.__key__.id
Where
ap.application_status in ("APPROVED","SUBMITTED","DRAFT_CORRECTION") and term_code="F2-2024" AND application_type="FOUNDATION")

-- and course_code IN ('HS1001','HS1002','CS1001','CS1002','MA1001','MA1002','MA1003','MA1004','CS2001','CS2002','CS2003','CS2004','CS2005','CS2006','CS2007','CS2008','MS2001','MS2002','SE2001','SE2002')

order by marks



UPDATE
    t_score_calculation a,
    t_score_calculation_F1_2024 b
SET 
    a.OPPE1 = b.OPPE1,
    a.OPPE2 = b.OPPE2 
WHERE
    a.Email = b.Email AND a.course_code = b.course_code AND a.type  IN('REPEAT_END_TERM_ONLY') AND a.course_code="CS2005";









UPDATE
    `t_score_calculation`
SET 
    level = "DEGREE"
WHERE
    `Program` = "DS" 
    AND level IS NULL 
    AND Email IN (
        SELECT Email FROM (
            SELECT
                Email
            FROM
                t_score_calculation
            WHERE
                `Program` = "DS" 
                AND level IS NULL 
                AND course_code NOT IN (
                    'HS1001', 'HS1002', 'CS1001', 'CS1002', 
                    'MA1001', 'MA1002', 'MA1003', 'MA1004', 
                    'CS2001', 'CS2002', 'CS2003', 'CS2004', 
                    'CS2005', 'CS2006', 'CS2007', 'CS2008', 
                    'MS2001', 'MS2002', 'SE2001', 'SE2002'
                )
        ) AS temp_table
    );



SELECT 
    check_eligibility,
    SUM(IF(id < 60000, 1, 0)) AS KP,
    SUM(IF(id >= 60000 AND id < 80001, 1, 0)) AS AM,
    SUM(IF(id >= 80001 AND id < 100001, 1, 0)) AS SUN,
    SUM(IF(id >= 100001, 1, 0)) AS AVI,count(*) as total
FROM student_history
GROUP BY check_eligibility;




SELECT
  ac.email,  ac.student_email,course_code,test.test_code,CONCAT(ac.student_email,course_code,test.test_code)  AS cont, marks 
FROM
  PRODUCTION_DATABASE.StudentMarks sm
JOIN
  PRODUCTION_DATABASE.Account ac
ON
  ac.__key__.id=sm.account.id
JOIN
  PRODUCTION_DATABASE.Test test
ON
  test.__key__.id=sm.test.id
JOIN
  PRODUCTION_DATABASE.Term term
ON
  term.__key__.id=sm.term.id
JOIN
  PRODUCTION_DATABASE.Course cc
ON
  cc.__key__.id=sm.course.id  
WHERE  marks!=-3 and
test_code IN ('GAA','QUIZ1','QUIZ2','END_EXAM','PROGRAMMING_QUIZ_1','PROGRAMMING_QUIZ_2','OPPE_RESULT','WEEKLY_MOCK_AVERAGE','AVG_ACTIVITY','VMT','BPT','NPPE1','NPPE2','GPA','GRPA','COURSE_PROJECT','COURSE_PROJECT_2','COURSE_PROJECT_3','LAB_SCORE','BONUS','LE','LV',"GRPA_AVERAGE")
AND (sm.pseudo_deleted=0 OR sm.pseudo_deleted is null)
AND term.term_code="F3-2024" and student_email is not null order by marks desc;


SELECT
  SUM(GAA <> '') AS gaa_count,
  SUM(QUIZ1 <> '') AS quiz1_count,
  SUM(QUIZ2 <> '') AS quiz2_count,
  SUM(END_EXAM <> '') AS end_exam_count,
  SUM(PROGRAMMING_QUIZ_1 <> '') AS oppe1,
  SUM(PROGRAMMING_QUIZ_2 <> '') AS oppe2,
  SUM(AVG_ACTIVITY <> '') AS activity,
  
  -- Total of all non-empty values across the columns
  (
    SUM(GAA <> '') +
    SUM(QUIZ1 <> '') +
    SUM(QUIZ2 <> '') +
    SUM(END_EXAM <> '') +
    SUM(PROGRAMMING_QUIZ_1 <> '') +
    SUM(PROGRAMMING_QUIZ_2 <> '') +
    SUM(AVG_ACTIVITY <> '')
  ) AS total_non_empty
FROM t_score_calculation;


 

SELECT
  ac.student_email, 
  course_code,
  test.test_code, 
  marks


FROM
  PRODUCTION_DATABASE.StudentMarks sm
JOIN
  PRODUCTION_DATABASE.Account ac
ON
  ac.__key__.id=sm.account.id
JOIN
  PRODUCTION_DATABASE.Test test
ON
  test.__key__.id=sm.test.id
JOIN
  PRODUCTION_DATABASE.Term term
ON
  term.__key__.id=sm.term.id
JOIN
  PRODUCTION_DATABASE.Course cc
ON
  cc.__key__.id=sm.course.id  
WHERE  
term.term_code="F1-2025" 
AND test.test_code IN ("GAA")
AND course_code="CS1002"
AND (sm.pseudo_deleted=0 OR sm.pseudo_deleted is null)  AND student_email is not null




SELECT 
    q1.qpid,
    q1.shift,

    CASE WHEN q1.courseid <> q2.courseid THEN 'DIFF' ELSE 'MATCH' END AS courseid_status,
    CASE WHEN q1.type <> q2.type THEN 'DIFF' ELSE 'MATCH' END AS type_status,
    CASE WHEN q1.mark <> q2.mark THEN 'DIFF' ELSE 'MATCH' END AS mark_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.qustion), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.qustion), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS question_status,

    CASE WHEN q1.option_id_sequence <> q2.option_id_sequence THEN 'DIFF' ELSE 'MATCH' END AS option_id_sequence_status,
    CASE WHEN q1.correct_option_id <> q2.correct_option_id THEN 'DIFF' ELSE 'MATCH' END AS correct_option_id_status,
    CASE WHEN q1.option_count <> q2.option_count THEN 'DIFF' ELSE 'MATCH' END AS option_count_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.correct_option), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.correct_option), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS correct_option_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option1), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option1), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option1_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option2), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option2), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option2_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option3), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option3), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option3_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option4), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option4), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option4_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option5), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option5), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option5_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option6), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option6), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option6_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option7), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option7), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option7_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option8), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option8), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option8_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option9), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option9), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option9_status,

    CASE 
      WHEN REGEXP_REPLACE(TRIM(q1.option10), '\\s+', ' ') 
           <> REGEXP_REPLACE(TRIM(q2.option10), '\\s+', ' ') 
      THEN 'DIFF' ELSE 'MATCH' 
    END AS option10_status

FROM qp q1
JOIN qp_py q2 
  ON q1.qpid = q2.qpid 
  -- AND q1.shift = q2.shift

WHERE 
    (
      q1.courseid <> q2.courseid OR
      q1.type <> q2.type OR
      q1.mark <> q2.mark OR
      REGEXP_REPLACE(TRIM(q1.qustion), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.qustion), '\\s+', ' ') OR
      q1.option_id_sequence <> q2.option_id_sequence OR
      q1.correct_option_id <> q2.correct_option_id OR
      q1.option_count <> q2.option_count OR
      REGEXP_REPLACE(TRIM(q1.correct_option), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.correct_option), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option1), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option1), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option2), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option2), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option3), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option3), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option4), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option4), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option5), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option5), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option6), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option6), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option7), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option7), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option8), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option8), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option9), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option9), '\\s+', ' ') OR
      REGEXP_REPLACE(TRIM(q1.option10), '\\s+', ' ') <> REGEXP_REPLACE(TRIM(q2.option10), '\\s+', ' ')
    );

PDSA

============================

MA1001
CS1001
CS2007