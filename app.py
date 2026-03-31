import os
from typing import Any, Dict

from fastapi import Body, FastAPI, HTTPException
from pymongo import MongoClient
from pymongo.read_preferences import ReadPreference
from pymongo.write_concern import WriteConcern
from pymongo.errors import PyMongoError


app = FastAPI(title="CS498 HW3 API")

DB_NAME = "ev_db"
COLLECTION_NAME = "vehicles"

MONGO_CLUSTER_HOST = "hw3-cluster.pkvcxgo.mongodb.net"


def build_mongo_uri() -> str:
    username = os.getenv("MONGO_USERNAME")
    password = os.getenv("MONGO_PASSWORD")

    if not username or not password:
        raise ValueError(
            "MONGO_USERNAME or MONGO_PASSWORD is not set. "
            "Please run:\n"
            "export MONGO_USERNAME='your_username'\n"
            "export MONGO_PASSWORD='your_password'"
        )

    return (
        f"mongodb+srv://{username}:{password}"
        f"@{MONGO_CLUSTER_HOST}/?retryWrites=true&w=majority&appName=hw3-Cluster"
    )


try:
    mongo_uri = build_mongo_uri()
    client = MongoClient(mongo_uri)

    client.admin.command("ping")

    db = client[DB_NAME]
    base_collection = db[COLLECTION_NAME]

except Exception as e:
    client = None
    db = None
    base_collection = None
    startup_error = str(e)
else:
    startup_error = None


def get_collection():
    if base_collection is None:
        raise HTTPException(status_code=500, detail=f"MongoDB not initialized: {startup_error}")
    return base_collection


@app.get("/")
def root() -> Dict[str, str]:
    return {"message": "CS498 HW3 API is running"}

@app.post("/insert-fast")
def insert_fast(record: Dict[str, Any] = Body(...)) -> Dict[str, str]:
    try:
        collection = get_collection().with_options(
            write_concern=WriteConcern(w=1)
        )
        result = collection.insert_one(record)
        return {"inserted_id": str(result.inserted_id)}
    except PyMongoError as e:
        raise HTTPException(status_code=500, detail=f"insert-fast failed: {str(e)}")


@app.post("/insert-safe")
def insert_safe(record: Dict[str, Any] = Body(...)) -> Dict[str, str]:
    try:
        collection = get_collection().with_options(
            write_concern=WriteConcern(w="majority")
        )
        result = collection.insert_one(record)
        return {"inserted_id": str(result.inserted_id)}
    except PyMongoError as e:
        raise HTTPException(status_code=500, detail=f"insert-safe failed: {str(e)}")

@app.get("/count-tesla-primary")
def count_tesla_primary() -> Dict[str, int]:
    try:
        collection = get_collection().with_options(
            read_preference=ReadPreference.PRIMARY
        )
        count = collection.count_documents({"Make": "TESLA"})
        return {"count": count}
    except PyMongoError as e:
        raise HTTPException(status_code=500, detail=f"count-tesla-primary failed: {str(e)}")

@app.get("/count-bmw-secondary")
def count_bmw_secondary() -> Dict[str, int]:
    try:
        collection = get_collection().with_options(
            read_preference=ReadPreference.SECONDARY_PREFERRED
        )
        count = collection.count_documents({"Make": "BMW"})
        return {"count": count}
    except PyMongoError as e:
        raise HTTPException(status_code=500, detail=f"count-bmw-secondary failed: {str(e)}")