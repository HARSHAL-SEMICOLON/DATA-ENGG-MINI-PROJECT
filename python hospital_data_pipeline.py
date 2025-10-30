import pandas as pd
import numpy as np
import re
from pymongo import MongoClient

# === FILE PATHS ===
PATIENTS_CSV = r"D:\Data Engineering Project\patients.csv"
ACCESS_LOGS_CSV = r"D:\Data Engineering Project\access_logs.csv"

# === MONGODB CONFIG ===
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "HospitalDB"

# === HELPER FUNCTIONS ===
def clean_phone(phone):
    """Keep only 10-digit numbers."""
    if pd.isna(phone):
        return np.nan
    phone = re.sub(r'\D', '', str(phone))
    return phone if len(phone) == 10 else np.nan

def clean_email(email):
    """Validate email format."""
    if pd.isna(email):
        return np.nan
    email = str(email).strip()
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return email if re.match(pattern, email) else np.nan

# === LOAD CSV FILES ===
print(" Loading CSV files...")
patients_df = pd.read_csv(PATIENTS_CSV)
access_logs_df = pd.read_csv(ACCESS_LOGS_CSV)
print(f" Loaded {len(patients_df)} patients, {len(access_logs_df)} logs.")

# === CLEAN PATIENTS DATA ===
print("Cleaning patients data...")
patients_df.drop_duplicates(subset=["patient_id"], inplace=True)
patients_df["phone"] = patients_df["phone"].apply(clean_phone)
patients_df["email"] = patients_df["email"].apply(clean_email)
patients_df["age"] = patients_df["age"].fillna(patients_df["age"].mean()).astype(int)
patients_df["admitted_on"] = pd.to_datetime(patients_df["admitted_on"], errors="coerce")
patients_df["admitted_on"] = patients_df["admitted_on"].dt.strftime("%Y-%m-%d")
patients_df.dropna(subset=["patient_id", "name"], inplace=True)
print(f"Cleaned Patients: {len(patients_df)} records remain.")

# === CLEAN ACCESS LOGS ===
print("🧹 Cleaning access logs...")
access_logs_df.dropna(subset=["user", "action"], inplace=True)
access_logs_df["timestamp"] = pd.to_datetime(access_logs_df["timestamp"], errors="coerce")
access_logs_df.dropna(subset=["timestamp"], inplace=True)
access_logs_df["record_id"] = access_logs_df["record_id"].astype(str)
print(f"Cleaned Access Logs: {len(access_logs_df)} records remain.")

# === MERGE LOGS WITH PATIENTS (for analysis) ===
merged_df = access_logs_df.merge(
    patients_df,
    left_on="record_id",
    right_on="patient_id",
    how="left"
)
print(f"Merged dataset: {len(merged_df)} total records.")

# === CONNECT TO MONGODB ===
print(" Connecting to MongoDB...")
client = MongoClient(MONGO_URI)
db = client[DB_NAME]

# Clear old collections
db.Patients.delete_many({})
db.AccessLogs.delete_many({})
db.CleanedData.delete_many({})

# Insert data
db.Patients.insert_many(patients_df.to_dict(orient="records"))
db.AccessLogs.insert_many(access_logs_df.to_dict(orient="records"))
db.CleanedData.insert_many(merged_df.to_dict(orient="records"))

print(" Data successfully inserted into MongoDB.")
print(f" Patients: {db.Patients.count_documents({})}")
print(f" Logs: {db.AccessLogs.count_documents({})}")
print(f" Merged Clean Data: {db.CleanedData.count_documents({})}")

# === OPTIONAL: EXPORT CLEANED DATA FOR POWER BI ===
print("Exporting cleaned data to CSV for Power BI...")
patients_df.to_csv(r"D:\Data Engineering Project\patients_cleaned.csv", index=False)
access_logs_df.to_csv(r"D:\Data Engineering Project\access_logs_cleaned.csv", index=False)
merged_df.to_csv(r"D:\Data Engineering Project\cleaned_data.csv", index=False)

print("\n Ready for Power BI connection!")
print("   MongoDB URI: mongodb://localhost:27017/HospitalDB")
print("   Collections: Patients, AccessLogs, CleanedData")
print("   CSVs saved at: D:\\Data Engineering Project\\")
