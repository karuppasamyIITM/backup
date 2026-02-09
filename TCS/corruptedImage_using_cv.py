import cv2
import os
import pandas as pd

# Folder containing images
folder_path = r"D:\End_Term_Profile\Sign"  # Use raw string (r"") to avoid issues with backslashes
csv_output = "corrupted_images.csv"

# List to store corrupted file details
corrupted_files = []
i = 0  # Counter for processed images

# Check each file in the folder
for filename in os.listdir(folder_path):
    file_path = os.path.join(folder_path, filename)

    # Check if it's an image file (filter extensions)
    if filename.lower().endswith('.jpg'):
        image = cv2.imread(file_path)

        # If image is None, it's corrupted
        if image is None:
            print(f"Corrupted: {filename}")
            corrupted_files.append([filename, file_path])
        else:
            i += 1
            print(f"Processed: {i} -> {filename}")

# If corrupted files exist, save to CSV
if corrupted_files:
    df = pd.DataFrame(corrupted_files, columns=["Filename", "Filepath"])
    df.to_csv(csv_output, index=False)
    print(f"Corrupted files list saved to {csv_output}")
else:
    print("No corrupted images found.")
