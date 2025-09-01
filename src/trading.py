from database import users_collection, orders_collection, ticks_collection
from datetime import datetime
from pymongo import ReturnDocument
from models import order_helper
from bson import ObjectId

def get_latest_price(symbol: str) -> float | None:
    doc = ticks_collection.find_one({"ticker": symbol.upper()}, sort=[("timestamp", -1)])
    if not doc:
        return None
    return float(doc["close"])

def ensure_user_exists(username: str):
    user = users_collection.find_one({"username": username})
    if not user:
        # create default user minimal schema (this can be removed if your user service already has users)
        users_collection.insert_one({
            "username": username,
            "full_name": None,
            "password_hash": "",    # if created locally: set properly
            "join_date": datetime.utcnow(),
            "cash_balance": 100000.0,  # seed balance for testing
            "holdings": {}
        })
        user = users_collection.find_one({"username": username})
    return user

def place_market_order(username: str, symbol: str, qty: int, side: str):
    """
    side: "buy" or "sell"
    naive market execution at latest price.
    """
    user = ensure_user_exists(username)
    symbol = symbol.upper()
    price = get_latest_price(symbol)
    if price is None:
        raise ValueError("No market data for symbol")

    total = price * qty

    # atomic-ish update using find_one_and_update
    if side == "buy":
        # check cash
        if user.get("cash_balance", 0.0) < total:
            raise ValueError("Insufficient funds")
        # deduct cash and add holdings
        updated = users_collection.find_one_and_update(
            {"username": username, "cash_balance": {"$gte": total}},
            {
                "$inc": {"cash_balance": -total, f"holdings.{symbol}": qty}
            },
            return_document=ReturnDocument.AFTER
        )
        if not updated:
            raise ValueError("Insufficient funds (race)")
    else:
        # sell: check holdings
        current_qty = user.get("holdings", {}).get(symbol, 0)
        if current_qty < qty:
            raise ValueError("Insufficient holdings to sell")
        updated = users_collection.find_one_and_update(
            {"username": username, f"holdings.{symbol}": {"$gte": qty}},
            {
                "$inc": {"cash_balance": total, f"holdings.{symbol}": -qty}
            },
            return_document=ReturnDocument.AFTER
        )
        if not updated:
            raise ValueError("Insufficient holdings (race)")

    # create order entry
    order_doc = {
        "user": username,
        "symbol": symbol,
        "qty": qty,
        "side": side,
        "price": price,
        "timestamp": datetime.utcnow()
    }
    oid = orders_collection.insert_one(order_doc).inserted_id
    order_doc["_id"] = oid
    return order_helper(order_doc)
