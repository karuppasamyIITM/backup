import pandas as pd
import itertools
from collections import defaultdict, Counter

# === Step 1: Load Data ===
students_df = pd.read_csv("C:/ksams/API/Automation/TCS/CSV/StudentCourse.csv")  # columns: email, course_code
courses_df = pd.read_csv("C:/ksams/API/Automation/TCS/CSV/Course.csv")          # column: course_code

valid_courses = set(courses_df['course_code'])

# === Step 2: Clean student data (remove invalid courses) ===
students_df = students_df[students_df['course_code'].isin(valid_courses)]

# === Step 3: Build student -> course list map ===
student_courses = students_df.groupby('email')['course_code'].apply(set).to_dict()

# === Step 4: Build conflict graph between courses ===
conflict_graph = defaultdict(set)
for courses in student_courses.values():
    for c1, c2 in itertools.combinations(courses, 2):
        conflict_graph[c1].add(c2)
        conflict_graph[c2].add(c1)

# Ensure all valid courses are in the graph (even with no edges)
for course in valid_courses:
    _ = conflict_graph[course]

# === Step 5: Initial greedy course-to-session assignment ===
course_session = {}
sorted_courses = sorted(conflict_graph, key=lambda x: -len(conflict_graph[x]))  # highest degree first

for course in sorted_courses:
    neighbor_sessions = [course_session.get(n) for n in conflict_graph[course] if n in course_session]
    s1 = neighbor_sessions.count(0)
    s2 = neighbor_sessions.count(1)
    course_session[course] = 0 if s1 <= s2 else 1

# === Step 6: Adjust per-student to ensure max 2 per session ===
# Reverse map: student -> session -> list of courses
student_sessions = {email: {0: [], 1: []} for email in student_courses}
for email, courses in student_courses.items():
    for c in courses:
        sess = course_session.get(c)
        if sess is not None:
            student_sessions[email][sess].append(c)

# Adjust session allocation if any session exceeds 2 courses
for email, sess_map in student_sessions.items():
    for sess in [0, 1]:
        while len(sess_map[sess]) > 2:
            move_course = sess_map[sess].pop()
            other_sess = 1 - sess
            if len(sess_map[other_sess]) < 2:
                sess_map[other_sess].append(move_course)
                course_session[move_course] = other_sess
            else:
                # Force assign to both if cannot shift
                # Special marker: 2 = both sessions
                course_session[move_course] = 2

# === Step 7: Save course-session mapping ===
course_session_df = pd.DataFrame([
    (course, 'Session 1' if sess == 0 else 'Session 2' if sess == 1 else 'Both') 
    for course, sess in course_session.items()
], columns=['course_code', 'session'])

course_session_df.to_csv("course_session_mapping.csv", index=False)
print("✅ course_session_mapping.csv generated.")

# === Step 8: Merge with student data ===
merged_df = pd.merge(students_df, course_session_df, on='course_code', how='left')

# === Step 9: Create compact per-student plan (max 2 per session) ===
# Expand courses marked "Both" to appear in both sessions
both_df = merged_df[merged_df['session'] == 'Both']
session1_df = merged_df.copy()
session2_df = merged_df.copy()

session1_df.loc[session1_df['session'] == 'Both', 'session'] = 'Session 1'
session2_df.loc[session2_df['session'] == 'Both', 'session'] = 'Session 2'

final_df = pd.concat([session1_df, session2_df], ignore_index=True)

pivot_df = final_df.groupby(['email', 'session'])['course_code'] \
    .apply(lambda x: ', '.join(sorted(x))).unstack(fill_value='') \
    .reset_index()

# Sort columns: email, Session 1, Session 2
session_cols = sorted([col for col in pivot_df.columns if col != 'email'])
pivot_df = pivot_df[['email'] + session_cols]

pivot_df.to_csv("student_exam_plan_compact.csv", index=False)
print("✅ student_exam_plan_compact.csv generated.")
