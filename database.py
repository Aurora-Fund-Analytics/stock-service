import os
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING
from pymongo.collection import Collection

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://admin:password@localhost:27017/")
DB_NAME = os.getenv("DB_NAME", "main")

_client = MongoClient(MONGO_URI)
db = _client[DB_NAME]

# collections
ticks_collection: Collection = db["ticks"]          # raw tick/candle data
tickers_collection: Collection = db["tickers"]      # watched tickers + config
orders_collection: Collection = db["orders"]        # executed orders history
users_collection: Collection = db["users"]          # user data (shared)
portfolios_collection: Collection = db["portfolios"]# optional per-user snapshots

# indexes
ticks_collection.create_index([("ticker", ASCENDING), ("timestamp", ASCENDING)])
tickers_collection.create_index("symbol", unique=True)
orders_collection.create_index([("user_id", ASCENDING), ("timestamp", ASCENDING)])
users_collection.create_index("username", unique=True)
portfolios_collection.create_index("user_id", unique=True)
