
# Load both CSVs

import pandas as pd

file1 = "C:/Users/karup/Downloads/qp_py.csv"
file2 = "C:/Users/karup/Downloads/qp.csv"

# === Load Data ===
df1 = pd.read_csv(file1)
df2 = pd.read_csv(file2)

# === Define primary key columns ===
keys = ['qpid', 'shift']
# === Ensure same data types for keys ===
for key in keys:
    df1[key] = df1[key].astype(str).str.strip()
    df2[key] = df2[key].astype(str).str.strip()
# === Merge on Primary Keys ===
merged = df1.merge(df2, on=keys, how='outer', suffixes=('_file1', '_file2'), indicator=True)

# === Separate missing rows ===
only_in_file1 = merged[merged['_merge'] == 'left_only']
only_in_file2 = merged[merged['_merge'] == 'right_only']
in_both = merged[merged['_merge'] == 'both']

# === Compare Columns ===
diff_data = []

for _, row in in_both.iterrows():
    record = {k: row[k] for k in keys}
    diff_found = False
    for col in df1.columns:
        if col not in keys:
            v1 = row.get(f"{col}_file1", "")
            v2 = row.get(f"{col}_file2", "")
            same = (str(v1).strip() == str(v2).strip()) or (pd.isna(v1) and pd.isna(v2))

            record[f"{col}_file1"] = v1
            record[f"{col}_file2"] = v2
            record[f"{col}_diff"] = "TRUE" if same else "FALSE"
            
            if not same:
                diff_found = True

    if diff_found:
        diff_data.append(record)

# === Build differences DataFrame ===
differences_df = pd.DataFrame(diff_data)

# === Save Output CSVs ===
# only_in_file1.to_csv("only_in_file1.csv", index=False)
# only_in_file2.to_csv("only_in_file2.csv", index=False)
differences_df.to_csv("differences_detailed.csv", index=False)

# === Summary ===
print("✅ Comparison done!")
# print(f"Only in file1: {len(only_in_file1)}")
# print(f"Only in file2: {len(only_in_file2)}")
print(f"Rows with differences: {len(differences_df)}")
