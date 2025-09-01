from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from database import tickers_collection, ticks_collection, users_collection, orders_collection
from src.schemas import TickerIn, PricePoint, BuySellRequest, OrderOut, PortfolioOut, TickerOut
from src.auth import get_current_username
from src.collectors import start_scheduler, fetch_and_store_once
from src.trading import place_market_order, get_latest_price
from datetime import datetime
from bson import ObjectId


app = FastAPI(title="Stock Microservice")

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

# start scheduler at app startup
@app.on_event("startup")
def startup_event():
    # optionally set interval from env; default 60s
    start_scheduler(interval_seconds=60)

# Ticker management
@app.post("/watch", response_model=TickerOut)
def watch_ticker(t: TickerIn, username: str = Depends(get_current_username)):
    s = t.symbol.upper()
    existing = tickers_collection.find_one({"symbol": s})
    if existing:
        return {"symbol": s, "name": existing.get("name"), "interval_seconds": existing.get("interval_seconds", 60)}
    tickers_collection.insert_one({"symbol": s, "added_by": username, "added_at": datetime.utcnow(), "interval_seconds": 60})
    # immediate fetch once
    fetch_and_store_once(s)
    return {"symbol": s, "name": None, "interval_seconds": 60}

@app.get("/tick/latest/{symbol}")
def latest(symbol: str):
    doc = ticks_collection.find_one({"ticker": symbol.upper()}, sort=[("timestamp", -1)])
    if not doc:
        raise HTTPException(status_code=404, detail="No data")
    return {
        "ticker": doc["ticker"],
        "timestamp": doc["timestamp"],
        "open": doc["open"],
        "high": doc["high"],
        "low": doc["low"],
        "close": doc["close"],
        "volume": doc["volume"]
    }

# Simple search: last N points
@app.get("/ticks/{symbol}")
def get_ticks(symbol: str, limit: int = 100):
    cursor = ticks_collection.find({"ticker": symbol.upper()}).sort("timestamp", -1).limit(limit)
    return list(cursor)


# Trading endpoints
@app.post("/orders/buy", response_model=OrderOut)
def buy(req: BuySellRequest, username: str = Depends(get_current_username)):
    try:
        o = place_market_order(username, req.symbol, req.qty, "buy")
        return o
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    

@app.post("/orders/sell", response_model=OrderOut)
def sell(req: BuySellRequest, username: str = Depends(get_current_username)):
    try:
        o = place_market_order(username, req.symbol, req.qty, "sell")
        return o
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    

@app.get("/portfolio", response_model=PortfolioOut)
def get_portfolio(username: str = Depends(get_current_username)):
    user = users_collection.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "username": username,
        "cash_balance": user.get("cash_balance", 0.0),
        "holdings": user.get("holdings", {})
    }


@app.get("/orders")
def list_orders(username: str = Depends(get_current_username), limit: int = 100):
    cursor = orders_collection.find({"user": username}).sort("timestamp", -1).limit(limit)
    return list(cursor)
