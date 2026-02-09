import pandas as pd
import numpy as np

# Load the data
file_path = "CSV/updated_ht_details.csv"  # Change this to your actual file path
df = pd.read_csv(file_path)

# Convert city_code to integers (handling NaN values)
df['city_code'] = df['city_code'].fillna(0).astype(int)

# Function to shuffle course_code within each city_code and reset serial numbers
def shuffle_and_assign_serial(group):
    group = group.sample(frac=1, random_state=42).reset_index(drop=True)  # Shuffle
    group['serial_no'] = np.arange(1, len(group) + 1)  # Assign serial numbers
    return group

# Apply the function to each city_code group
# df = df.groupby('city_code', group_keys=False).apply(shuffle_and_assign_serial)
df = df.groupby(['city_code', 'shift'], group_keys=False).apply(shuffle_and_assign_serial)


# Save the updated DataFrame
output_file_path = "CSV/updated_ht_details_with_shuffling.csv"
df.to_csv(output_file_path, index=False)

print(f"Updated file saved as {output_file_path}")