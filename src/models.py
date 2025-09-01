from bson import ObjectId
from datetime import datetime
from typing import Dict

def order_helper(o) -> Dict:
    return {
        "id": str(o["_id"]),
        "user": o["user"],
        "symbol": o["symbol"],
        "qty": o["qty"],
        "side": o["side"],
        "price": o["price"],
        "timestamp": o["timestamp"],
    }

def user_helper(u) -> Dict:
    return {
        "id": str(u["_id"]),
        "username": u["username"],
        "full_name": u.get("full_name"),
        "join_date": u.get("join_date"),
        "cash_balance": u.get("cash_balance", 0.0),
        "holdings": u.get("holdings", {}),
    }
