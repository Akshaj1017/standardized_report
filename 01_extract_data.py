######## IMPORT ALL NECESSARY LIBRARIES ##############################################################################
import requests
import json
from dotenv import load_dotenv
import os
import time
import sys

print("Extracting Data From Metabase")

######## DEFINE EVENT ID #############################################################################################
#event_id = 220412
if len(sys.argv) < 2:
    raise ValueError("❌ ERROR: No event_id provided")

event_id = sys.argv[1]

######## Authenticate & start session ################################################################################
load_dotenv()
USERNAME = os.getenv("METABASE_USERNAME")
PASSWORD = os.getenv("METABASE_PASSWORD")
METABASE_URL = "https://metabase.dev.beappic.com"


session = requests.post(f"{METABASE_URL}/api/session", json={
    "username": USERNAME,
    "password": PASSWORD
})


token = session.json()["id"]
headers = {
    "Content-Type": "application/json",
    "X-Metabase-Session": token
}

########### Create raw data directory in case it does not exist yet
# Define the directory path
raw_data_dir = "raw_data"

# Create the directory if it doesn't exist
if not os.path.exists(raw_data_dir):
    os.makedirs(raw_data_dir)
    print(f"Created directory: {raw_data_dir}")
else:
    print(f"Directory already exists: {raw_data_dir}")



all_query_results = []


########### Function used to EXTRACT QUERIES ###########################

########### Function used to EXTRACT QUERIES ###########################
def metabase_query(filepath, replacements: dict, file_name):

    print("starting query")

    with open(filepath, "r") as f:
        sql = f.read()
    for key, value in replacements.items():
        sql = sql.replace(f"{{{{{key}}}}}", str(value))  # replaces {{EVENT_ID}} etc.

    print(sql)

    payload = {
        "name": f"api request for {event_id}",
        "dataset_query": {
            "database": 2,
            "type": "native",
            "native": {
                "query":
                    sql
            },
        },
        "display": "table",
        "visualization_settings": {},
        "collection_id": 38
    }

    response = requests.post(
        f"{METABASE_URL}/api/card",
        headers=headers,
        json=payload
    )

    print(response.json())

    card_id = response.json()["id"]  # Save this for reuse

    extract_query = requests.post(
        f"{METABASE_URL}/api/card/{card_id}/query/json",
        headers=headers
    )

    data = extract_query.json()  # Not the response object itself!

    with open(f"raw_data/{file_name}.json", "w") as f:
        json.dump(data, f, indent=2)

    # Load the JSON file
    with open(f"raw_data/{file_name}.json") as f:
        json_data = json.load(f)

    # Print a preview
    for row in json_data[:5]:
        print(row)


  # Delete the card after extraction
    delete_response = requests.delete(
        f"{METABASE_URL}/api/card/{card_id}",
        headers=headers
    )

    if delete_response.status_code == 204:
        print(f"Card {card_id} successfully deleted.")
    else:
        print(f"Failed to delete card {card_id}. Status code: {delete_response.status_code}")

    time.sleep(5)  # Pauses execution for 5 seconds


metabase_query(filepath="sql/query_written_reviews_festival", replacements={"event_id": event_id}, file_name="written_reviews")
metabase_query("sql/querry_review_general", {"event_id": event_id}, file_name="raw_review")
metabase_query("sql/query_checkin_data", {"event_id": event_id}, file_name="raw_checkin_data")
metabase_query("sql/query_event_info", {"event_id": event_id}, file_name="raw_event_info")
metabase_query("sql/query_most_liked_artist_by_age_demographic", {"event_id": event_id}, file_name="raw_most_liked_artist_by_age_demographic")
metabase_query("sql/query_most_liked_artists_by_country", {"event_id": event_id}, file_name="raw_most_liked_artists_by_country_data")
metabase_query("sql/query_most_well_liked_artist", {"event_id": event_id}, file_name="raw_most_well_liked_artist")
metabase_query("sql/query_performance_most_added_to_time_table", {"event_id": event_id}, file_name="raw_query_performance_most_added_to_time_table")
metabase_query("sql/query_review_scores_grouped_by_age_bins", {"event_id": event_id}, file_name="raw_query_review_scores_grouped_by_age_bins")
metabase_query(filepath="sql/query_all_company_events", replacements={"event_id": event_id}, file_name="company_level_information")