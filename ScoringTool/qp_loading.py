# -*- coding: utf-8 -*-
"""
Created on Mon Oct 27 10:50:14 2025

@author: karup
"""

import os
from openpyxl import load_workbook
import mysql.connector

# -----------------------------
# Configuration
# -----------------------------
INPUT_FOLDER = "C:\ksams\API\ScoringTool\Sheet\Questions/"   # 👈 change to your folder path (e.g. C:/ksams/API/Questions/)
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'test'
}


# -----------------------------
# Helper Functions
# -----------------------------
def parse_image_string(value):
    """Converts <image> references into HTML <img> tags."""
    if not value:
        return ''
    parts = str(value).split("<image>")
    out = ""
    for val in parts:
        ext = os.path.splitext(val)[-1].lower()
        if ext != ".jpg":
            out += val
        else:
            img_parts = val.split("_")
            if len(img_parts) == 5:
                out += f"<img src='qpimages/{img_parts[4].upper()}'>"
            else:
                out += f"<img src='qpimages/{img_parts[4].upper()}_{img_parts[5].upper()}'>"
    return out


def process_excel(filepath):
    """Extracts all question records from the given Excel file."""
    wb = load_workbook(filepath, data_only=True)
    sheet7 = wb.worksheets[7]
    sheet8 = wb.worksheets[8]

    without_ext = os.path.splitext(os.path.basename(filepath))[0]
    parts = without_ext.split("_", 1)
    courseid = parts[0]
    shiftget = parts[1] if len(parts) > 1 else ''

    rows = []

    for i in range(2, sheet7.max_row + 1):
        qid = sheet7[f"A{i}"].value
        qtype = sheet7[f"B{i}"].value
        mark = sheet7[f"E{i}"].value
        option_count = sheet7[f"GS{i}"].value

        # Option ID sequence
        option_id_sequence = []
        if option_count:
            start_index = sheet7[f"GS{i}"].column
            for opt_seq in range(1, int(option_count) + 1):
                cell = sheet7.cell(row=i, column=start_index + opt_seq)
                if cell.value:
                    option_id_sequence.append(str(cell.value))
        option_id_str = ",".join(option_id_sequence)

        # Question content
        question_raw = sheet8[f"D{i}"].value or ''
        question = parse_image_string(question_raw)

        # Correct option ID mapping
        correct_option = sheet8[f"K{i}"].value or ''
        correct_ids = []
        crct_opt_cnt = [x.strip() for x in str(correct_option).split(",") if x.strip()]
        if crct_opt_cnt and option_id_sequence:
            for value in crct_opt_cnt:
                try:
                    correct_ids.append(option_id_sequence[int(value) - 1])
                except (IndexError, ValueError):
                    continue
        correct_option_id = ",".join(correct_ids) if correct_ids else (sheet8[f"F{i}"].value or '')

        # Extract options (up to 10)
        options = []
        start_index = sheet8[f"K{i}"].column
        for o in range(1, 25):
            cell = sheet8.cell(row=i, column=start_index + o)
            if not cell.value:
                continue
            opts = parse_image_string(cell.value)
            options.append(opts)
            if len(options) >= 10:
                break

        while len(options) < 10:
            options.append(None)

        rows.append([
            courseid, shiftget, qid, qtype, mark, question,
            option_id_str, correct_option_id, option_count, correct_option,
            *options[:10]
        ])
    return rows


# -----------------------------
# Main Routine
# -----------------------------
def main():
    # Find all Excel files in folder
    files = [os.path.join(INPUT_FOLDER, f) for f in os.listdir(INPUT_FOLDER)
             if f.lower().endswith(('.xls', '.xlsx'))]

    if not files:
        print("❌ No Excel files found in folder:", INPUT_FOLDER)
        return

    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(prepared=True)

    insert_query = """
    INSERT INTO qp (
        courseid, shift, qpid, type, mark, qustion, 
        option_id_sequence, correct_option_id, option_count, correct_option, 
        option1, option2, option3, option4, option5, 
        option6, option7, option8, option9, option10
    ) VALUES (
        %s, %s, %s, %s, %s, %s, 
        %s, %s, %s, %s, 
        %s, %s, %s, %s, %s,
        %s, %s, %s, %s, %s
    )
    """

    for file in files:
        print(f"📘 Processing: {os.path.basename(file)}")
        try:
            data = process_excel(file)
            if not data:
                print(f"⚠️ No valid data in {file}")
                continue

            cursor.executemany(insert_query, data)
            conn.commit()
            print(f"✅ Inserted {cursor.rowcount} rows from {os.path.basename(file)}")

        except Exception as e:
            print(f"❌ Error in {file}: {e}")

    cursor.close()
    conn.close()
    print("🎉 All Excel files processed successfully.")


if __name__ == "__main__":
    main()
