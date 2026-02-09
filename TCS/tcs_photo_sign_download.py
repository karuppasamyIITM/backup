import os
from google.cloud import storage

# Set Google Cloud authentication
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = r"C:/ksams/API/Learning/PodInternalApp/hallticket.json"

################# INPUT #######################
bucket_name = "tcs_halltickets"  # Your bucket name
destination_folder = r"C:\ksams\API\Automation\DownloadFolder"  # Local folder to save downloaded files
folder_in_gcs = "testing_for_quiz1"  # GCS folder where files are located
##############################################

def download_folder_from_gcs(bucket_name, source_folder, destination_folder):
    """Downloads all files from a GCS folder to a local folder."""
    
    # Ensure the local destination folder exists
    if not os.path.exists(destination_folder):
        os.makedirs(destination_folder)
    
    # Initialize GCS client and get the bucket
    client = storage.Client()
    bucket = client.bucket(bucket_name)

    # List all objects in the source folder
    blobs = bucket.list_blobs(prefix=source_folder)
    
    for blob in blobs:
        # Set the local file path based on the GCS blob name
        destination_file_path = os.path.join(destination_folder, os.path.basename(blob.name))
        
        # Download the file
        try:
            blob.download_to_filename(destination_file_path)
            print(f"Downloaded {blob.name} to {destination_file_path}")
        except Exception as e:
            print(f"Error downloading {blob.name}: {e}")

# Download files from GCS
download_folder_from_gcs(bucket_name, folder_in_gcs, destination_folder)
