# -*- coding: utf-8 -*-
"""
Created on Tue Feb 25 01:10:09 2025
@author: karup
"""

import os
import argparse
import pandas as pd


def sql_escape(val):
    """Sanitize and escape input for SQL string insertion."""
    if pd.isna(val):
        return ''
    
    val = str(val).strip()  # Convert to string and strip whitespace
    val = val.replace("\\", "")  # Remove backslashes
    val = val.replace("'", " ")  # Escape single quotes for SQL
    val = val.replace('"', " ")  # Optionally escape double quotes too
    return val



def searchFiles(dirpath, sql_filepath):
    pwdpath = os.path.dirname(os.path.realpath(__file__))
    print(f"Running path: {pwdpath}")

    if not os.path.exists(dirpath):
        print(f"❌ Error: Directory {dirpath} does not exist.")
        return

    if not os.access(dirpath, os.R_OK):
        print(f"❌ Error: Path {dirpath} is not accessible.")
        return

    print(f"✅ Path {dirpath} validation OK\n")
    listfiles = os.listdir(dirpath)
    excel_files = [f for f in listfiles if f.endswith((".xls", ".xlsx"))]

    if not excel_files:
        print(f"❌ No Excel files found in {dirpath}.")
        return

    if not os.access(os.getcwd(), os.W_OK):
        print("❌ Error: No write permission for output.sql")
        return

    total_written = 0
    total_skipped = 0

    try:
        with open(sql_filepath, "w", encoding="utf-8") as sql_file:
            sql_file.write("-- SQL Dump for final_response_row_wise\n\n")

            for f in excel_files:
                fullfile = os.path.join(dirpath, f)

                try:
                    df = pd.read_excel(fullfile)
                    required_columns = {'RollNumber', 'Question ID', 'Selected Option ID/Value', 'Result', 'Score'}
                    missing_columns = required_columns - set(df.columns)

                    if missing_columns:
                        print(f"⚠️ Skipping {f} - Missing required columns: {missing_columns}")
                        continue

                    rows_written = 0
                    rows_skipped = 0

                    for _, row in df.iterrows():
                        if any(pd.isna(row[col]) for col in required_columns):
                            rows_skipped += 1
                            continue

                        sql = (
                            "INSERT INTO final_response_row_wise(`Hall Ticket Number`, `Question ID`, "
                            "`Selected Option ID/Value`, `Result`, `Score`) VALUES "
                            f"('{sql_escape(row['RollNumber'])}', '{sql_escape(row['Question ID'])}', "
                            f"'{sql_escape(row['Selected Option ID/Value'])}', '{sql_escape(row['Result'])}', "
                            f"'{sql_escape(row['Score'])}');\n"
                        )
                        sql_file.write(sql)
                        rows_written += 1

                    print(f"✅ Processed: {f} ({rows_written} rows, {rows_skipped} skipped)")
                    total_written += rows_written
                    total_skipped += rows_skipped

                except Exception as e:
                    print(f"❌ Error processing file {f}: {e}")

        if os.path.exists(sql_filepath):
            print(f"\n✅ SQL file successfully created: {sql_filepath}")
            print(f"🔢 Total rows written: {total_written}")
            print(f"⚠️ Total rows skipped due to missing data: {total_skipped}")
        else:
            print(f"\n❌ Error: SQL file was not created.")

    except Exception as e:
        print(f"❌ Error writing to {sql_filepath}: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert Excel responses to SQL inserts.")
    parser.add_argument(
        "--input-dir",
        default="C:/ksams/API/ScoringTool/Sheet/ToSql/",
        help="Directory containing Excel files"
    )
    parser.add_argument(
        "--output-file",
        default="C:/ksams/API/ScoringTool/Sheet/ToSql/output.sql",
        help="Path to save SQL output"
    )

    args = parser.parse_args()
    searchFiles(args.input_dir, args.output_file)
