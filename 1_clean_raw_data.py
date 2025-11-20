import pandas as pd
from datetime import datetime
import numpy as np
from geopy.distance import geodesic
import os

print("clean raw data file 1 started")

# ---------------------------
# Load raw check-in and event data
# ---------------------------
checkin_df = pd.read_json("raw_data/raw_checkin_data.json")
event_df = pd.read_json("raw_data/raw_event_info.json")
print(event_df)
# ---------------------------
# Convert birth_date to datetime and remove deleted entries
# ---------------------------
checkin_df["birth_date"] = pd.to_datetime(checkin_df["birth_date"], errors="coerce")
checkin_df = checkin_df[checkin_df["deleted_at"].isna()]  # Keep only non-deleted users

# ---------------------------
# Calculate user age in years
# ---------------------------
now = datetime.now()
checkin_df["age"] = (now - checkin_df["birth_date"]).dt.days // 365

# ---------------------------
# Clean and map gender values
# ---------------------------
# Convert gender to numeric to handle any malformed strings or nulls
checkin_df["gender"] = pd.to_numeric(checkin_df["gender"], errors="coerce")

# Map gender codes: 1 = male, 2 = female, all else = unknown/other
checkin_df["gender"] = checkin_df["gender"].map({1: "male", 2: "female"}).fillna("unknown/other")

# ---------------------------
# Standardize country code to uppercase
# ---------------------------
checkin_df["country"] = checkin_df["country"].str.upper()

# ---------------------------
# Clean city names: remove everything after a comma and capitalize
# ---------------------------
checkin_df["city"] = (
    checkin_df["city"]
    .astype(str)
    .str.split(",").str[0]  # Take only the first part before the comma
    .str.capitalize()
    .str.strip()
)
print(event_df.columns)
# ---------------------------
# Ensure latitude and longitude are numeric
# ---------------------------
for col in ["latitude", "longitude"]:
    checkin_df[col] = pd.to_numeric(checkin_df[col], errors="coerce")
    event_df[col] = pd.to_numeric(event_df[col], errors="coerce")

# ---------------------------
# Select the coordinates of the first event
# ---------------------------
event_lat = event_df.loc[0, "latitude"]
event_lon = event_df.loc[0, "longitude"]

# ---------------------------
# Function to calculate distance between user and event in km
# ---------------------------
def calculate_distance(row):
    if pd.isna(row["latitude"]) or pd.isna(row["longitude"]) or pd.isna(event_lat) or pd.isna(event_lon):
        return np.nan
    try:
        return geodesic((row["latitude"], row["longitude"]), (event_lat, event_lon)).km
    except:
        return np.nan

# ---------------------------
# Apply distance calculation to all users
# ---------------------------
checkin_df["distance_km"] = checkin_df.apply(calculate_distance, axis=1)


# ---------------------------
# Save cleaned check-in data
# --------------------------
clean_data_dir = "clean_data"

if not os.path.exists(clean_data_dir):
    os.makedirs(clean_data_dir)
    print(f"Created directory: {clean_data_dir}")
else:
    print(f"Directory already exists: {clean_data_dir}")



checkin_df.to_csv("clean_data/clean_checkin_data.csv", index=False)
print("clean data sucessfully saved")