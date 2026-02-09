import pandas as pd
import numpy as np

# Load the data
file_path = "CSV/updated_ht_details.csv"  
df = pd.read_csv(file_path)

# Convert city_code to integers, handling NaN
df['city_code'] = df['city_code'].fillna(0).astype(int)

# Shuffle and assign serial numbers per group
def shuffle_and_assign_serial(group):
    start_num = 5001 if group['shift'].iloc[0] == "S2" else 1
    shuffled = group.sample(frac=1, random_state=42).reset_index(drop=True)
    shuffled['serial_no'] = np.arange(start_num, start_num + len(shuffled))
    return shuffled

# Apply per (city_code, shift) group
df = (
    df.groupby(['city_code', 'shift'], group_keys=False)
      .apply(shuffle_and_assign_serial)
      .sort_values(['city_code', 'shift', 'serial_no'])
)

# Save
output_file_path = "CSV/updated_ht_details_with_shuffling.csv"
df.to_csv(output_file_path, index=False)

print(f"✅ Updated file saved as {output_file_path}")
