import os
from google.cloud import storage

# Set Google Cloud authentication
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = r"C:/ksams/API/Learning/PodInternalApp/hallticket.json"
################# INPUT #######################
source_folder = r"C:\ksams\API\Automation\HT"
folder_in_gcs="testing_for_quiz1"
##############################################
def upload_folder_to_gcs(bucket_name, source_folder, destination_folder):
    """Uploads all files from a local folder to a GCS bucket."""
    
    # Ensure the folder exists
    if not os.path.exists(source_folder):
        print(f"Error: The folder '{source_folder}' does not exist.")
        return

    client = storage.Client()
    bucket = client.bucket(bucket_name)

    # Iterate through all files in the folder
    for filename in os.listdir(source_folder):
        source_file_path = os.path.join(source_folder, filename)
        
        # Skip directories, only process files
        if os.path.isfile(source_file_path):
            destination_blob_name = f"{destination_folder}/{filename}"
            blob = bucket.blob(destination_blob_name)
            blob.upload_from_filename(source_file_path)
            # os.remove(source_file_path)
            print(f"Moved {source_file_path} to {bucket_name}/{destination_blob_name}") 

upload_folder_to_gcs("tcs_halltickets", source_folder, folder_in_gcs)
