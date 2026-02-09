# -*- coding: utf-8 -*-
"""
Created on Wed Jul 30 20:27:09 2025

@author: karup
"""

import os
from google.cloud import storage

# Set up authentication
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = r"C:/ksams/API/Learning/PodInternalApp/hallticket.json"

################# INPUT #######################
bucket_name = "tcs_halltickets"
gcs_folder = "BS updated-3rd-Aug"  # GCS folder path
local_download_path = r"C:\ksams\API\Automation\HT_Downloaded"
##############################################

def download_folder_from_gcs(bucket_name, gcs_folder, local_folder):
    client = storage.Client()
    bucket = client.bucket(bucket_name)

    blobs = bucket.list_blobs(prefix=gcs_folder + "/")

    if not os.path.exists(local_folder):
        os.makedirs(local_folder)

    file_count = 0
    for blob in blobs:
        # Skip folder placeholder
        if blob.name.endswith("/"):
            continue

        # Extract just the filename
        filename = os.path.basename(blob.name)
        local_file_path = os.path.join(local_folder, filename)

        blob.download_to_filename(local_file_path)
        print(f"Downloaded {blob.name} to {local_file_path}")
        file_count += 1

    if file_count == 0:
        print("No files found in the specified GCS folder.")
    else:
        print(f"\n✅ Downloaded {file_count} files from GCS.")

download_folder_from_gcs(bucket_name, gcs_folder, local_download_path)
