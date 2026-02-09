# -*- coding: utf-8 -*-
"""
Created on Thu Apr 10 18:16:01 2025

@author: karup
"""

import cv2
import os
import shutil

# === Configuration ===
reference_path = 'C:/Users/karup/Downloads/MANUALLY_UPLOADED_TCS_End_term_Photo_Sign/End_term_Profile/dummy_sign.jpg'              # Path to the reference image
source_folder = 'C:/Users/karup/Downloads/MANUALLY_UPLOADED_TCS_End_term_Photo_Sign/End_term_Profile/Sign'               # Folder with dynamic images
matched_folder = 'C:/Users/karup/Downloads/MANUALLY_UPLOADED_TCS_End_term_Photo_Sign/End_term_Profile/matched_sign_images'             # Where to copy similar images
match_threshold = 30                          # Adjust based on sensitivity

# Create output folder if it doesn't exist
os.makedirs(matched_folder, exist_ok=True)

# Load reference image
ref_img = cv2.imread(reference_path, cv2.IMREAD_GRAYSCALE)
if ref_img is None:
    print("Error loading reference image.")
    exit()

# ORB detector and matcher
orb = cv2.ORB_create()
bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

# Compute reference descriptors
ref_kp, ref_des = orb.detectAndCompute(ref_img, None)

# Loop through all images in the folder
for filename in os.listdir(source_folder):
    if not filename.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
        continue

    img_path = os.path.join(source_folder, filename)
    img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)

    if img is None:
        print(f"Skipping {filename}: failed to load.")
        continue

    kp, des = orb.detectAndCompute(img, None)
    if des is None:
        print(f"Skipping {filename}: no descriptors.")
        continue

    matches = bf.match(ref_des, des)
    matches = sorted(matches, key=lambda x: x.distance)

    good_matches = [m for m in matches if m.distance < 50]
    print(f"{filename}: {len(good_matches)} good matches")

    if len(good_matches) > match_threshold:
        print(f"✅ Copying {filename} to {matched_folder}")
        shutil.copy(img_path, os.path.join(matched_folder, filename))
    else:
        print(f"❌ {filename} is not similar enough.")
