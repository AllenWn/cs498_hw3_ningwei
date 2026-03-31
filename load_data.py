import csv
import os
import sys
import time
from typing import Any, Dict, List

from pymongo import MongoClient
from pymongo.errors import BulkWriteError, PyMongoError

MONGO_CLUSTER_HOST = "hw3-cluster.pkvcxgo.mongodb.net"

DB_NAME = "ev_db"
COLLECTION_NAME = "vehicles"

BATCH_SIZE = 1000

def build_mongo_uri() -> str:
    """Build MongoDB URI from environment variable."""
    username = os.getenv("MONGO_USERNAME")
    password = os.getenv("MONGO_PASSWORD")
    if not username or not password:
        raise ValueError(
            "Environment variable MONGO_USERNAME or MONGO_PASSWORD is not set. "
            "Please run:\n"
            "export MONGO_USERNAME='your_username'\n"
            "export MONGO_PASSWORD='your_db_password'"
        )
    return (
        f"mongodb+srv://{username}:{password}"
        f"@{MONGO_CLUSTER_HOST}/?appName=hw3-Cluster"
    )


def clean_value(value: str) -> Any:
    if value is None:
        return None

    value = value.strip()

    if value == "":
        return None

    numeric_candidate = value.replace(",", "")

    try:
        if numeric_candidate.isdigit() or (
            numeric_candidate.startswith("-") and numeric_candidate[1:].isdigit()
        ):
            return int(numeric_candidate)
    except Exception:
        pass

    # Try float
    try:
        return float(numeric_candidate)
    except ValueError:
        pass

    return value


def clean_row(row: Dict[str, str]) -> Dict[str, Any]:
    """Clean one CSV row into a MongoDB-friendly document."""
    cleaned: Dict[str, Any] = {}

    for key, value in row.items():
        clean_key = key.strip()
        cleaned[clean_key] = clean_value(value)

    return cleaned


def batch_insert(collection, batch: List[Dict[str, Any]], inserted_count: int) -> int:
    """Insert one batch and return updated inserted count."""
    if not batch:
        return inserted_count

    try:
        result = collection.insert_many(batch, ordered=False)
        inserted_count += len(result.inserted_ids)
        print(f"Inserted batch of {len(result.inserted_ids)} records. Total inserted: {inserted_count}")
    except BulkWriteError as e:
        print("Bulk write error occurred.")
        details = e.details
        successful = len(batch) - len(details.get("writeErrors", []))
        inserted_count += successful
        print(f"Partially inserted batch. Total inserted so far: {inserted_count}")
        print(f"Write errors: {len(details.get('writeErrors', []))}")
    except PyMongoError as e:
        print(f"MongoDB insertion error: {e}")
        raise

    return inserted_count


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python load_data.py <path_to_csv>")
        sys.exit(1)

    csv_path = sys.argv[1]

    if not os.path.exists(csv_path):
        print(f"CSV file not found: {csv_path}")
        sys.exit(1)

    start_time = time.time()

    try:
        mongo_uri = build_mongo_uri()
        client = MongoClient(mongo_uri)
        # Ping to verify connection
        client.admin.command("ping")
        print("Successfully connected to MongoDB Atlas.")
    except Exception as e:
        print(f"Failed to connect to MongoDB Atlas: {e}")
        sys.exit(1)

    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    inserted_count = 0
    batch: List[Dict[str, Any]] = []

    try:
        with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)

            if reader.fieldnames is None:
                print("CSV appears to have no header row.")
                sys.exit(1)

            print("CSV columns detected:")
            print(reader.fieldnames)
            print("Starting batch insertion...")

            for row_num, row in enumerate(reader, start=1):
                cleaned_doc = clean_row(row)
                batch.append(cleaned_doc)

                if len(batch) >= BATCH_SIZE:
                    inserted_count = batch_insert(collection, batch, inserted_count)
                    batch = []

            if batch:
                inserted_count = batch_insert(collection, batch, inserted_count)

    except Exception as e:
        print(f"Error while reading or processing CSV: {e}")
        sys.exit(1)

    try:
        total_count = collection.count_documents({})
        elapsed = time.time() - start_time

        print("\n===== Import Complete =====")
        print(f"Database: {DB_NAME}")
        print(f"Collection: {COLLECTION_NAME}")
        print(f"Inserted in this run: {inserted_count}")
        print(f"Total documents currently in collection: {total_count}")
        print(f"Elapsed time: {elapsed:.2f} seconds")

    except PyMongoError as e:
        print(f"Failed to verify document count: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
