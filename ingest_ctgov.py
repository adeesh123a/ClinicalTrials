import requests
from datetime import datetime, timezone
import json
import time
import snowflake.connector
import os


def extract_necessary_ingestion_fields(all_studies):
    ingested_at = datetime.now(timezone.utc)

    rows = []

    for study in all_studies:

        nct_id = (
            study
            .get("protocolSection", {})
            .get("identificationModule", {})
            .get("nctId")
        )

        if not nct_id:
            print("WARNING: Study without NCT_ID skipped")
            continue

        rows.append(
            (
                nct_id,
                json.dumps(study),
                ingested_at
            )
        )
        return rows


def fetch_ctgov_studies(base_url, params):
    all_studies = []
    page_token = None
    page_count = 0

    while True:
        # Append pageToken to parameters if it exists from the previous request
        if page_token:
            params["pageToken"] = page_token

        response = requests.get(base_url, params=params)
        response.raise_for_status()

        data = response.json()

        studies = data.get("studies", [])
        ingestion_data = extract_necessary_ingestion_fields(studies)
        all_studies.extend(ingestion_data)

        page_count += 1

        # Check for the nextPageToken key
        page_token = data.get("nextPageToken")

        # Stop the loop if there are no more pages
        if not page_token:
            break

        time.sleep(0.2)

    return all_studies


def get_connection():
    # Add Snowflake credentials or get it from param file
    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database="TEST_DB",
        schema="TEST_RAW"
    )
    return conn


def insert_into_raw(rows):
    conn = get_connection()
    cursor = conn.cursor()
    insert_sql = """
    INSERT INTO TEST_DB.TEST_RAW.RAW_CTGOV__STUDIES
    (
        NCT_ID,
        RAW_JSON,
        INGESTED_AT
    )
    SELECT
        %s,
        PARSE_JSON(%s),
        %s
    """
    cursor.executemany(insert_sql, rows)

    conn.commit()

    print(f"Loaded {len(rows)} studies into Snowflake")

    cursor.close()
    conn.close()


def main():

    base_url = "https://clinicaltrials.gov/api/v2/studies"

    params = {
        "filter.advanced": "AREA[StudyFirstSubmitDate]RANGE[2015-01-01, MAX] AND AREA[StudyType]INTERVENTIONAL AND (AREA[Phase]PHASE2 OR AREA[Phase]PHASE3)",
        "pageSize": 1000,
    }
    all_studies = fetch_ctgov_studies(base_url, params)
    insert_into_raw(all_studies)


if __name__ == "__main__":
    main()
