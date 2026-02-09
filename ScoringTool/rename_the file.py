import os
import re

folder_path = r"C:\ksams\API\ScoringTool\Sheet\ResponseSheet/"
file_ext=".xlsx"
# Parts to remove (case-insensitive)
remove_parts=[
"IIT_M_","IIT M AN EXAM ","IIT M FN EXAM ",
"_AN_EXAM_",
"_FN_EXAM_",
"_26_Oct_2025",
"DEGREE",
"DIPLOMA",
"ES_",
"QUALIFIER",
"IMPROVEMENT",
"FOUNDATION",
"DS_REATTEMPT",
"REATTEMPT","_NEW_1","_1","_23_Nov_2025","21_Dec_2025_1","_21_Dec_2025"
]

for filename in os.listdir(folder_path):
    print(filename)
    if filename.lower().endswith(file_ext):
        new_name = filename

        # Remove unwanted parts (case-insensitive)
        for part in remove_parts:
            new_name = re.sub(re.escape(part), "", new_name, flags=re.IGNORECASE)

        # Replace multiple underscores with one
        new_name = re.sub(r"__+", "_", new_name).strip("_")

        # Remove leading "Q" if followed by A-Z0-9
        new_name = re.sub(r'^Q(?=[A-Z0-9])', '', new_name)

        # Ensure extension
        if not new_name.lower().endswith(file_ext):
            new_name += file_ext

        src = os.path.join(folder_path, filename)
        dst = os.path.join(folder_path, new_name)

        if os.path.exists(dst):
            print(f"Skipping (already exists): {new_name}")
            continue

        os.rename(src, dst)
        print(f"Renamed: {filename} → {new_name}")
