import yfinance as yf
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
from database import tickers_collection, ticks_collection
import logging
import pandas as pd

logger = logging.getLogger("fetcher")
logger.setLevel(logging.INFO)

def fetch_and_store_once(symbol: str):
    # we will fetch last 1-minute bar using yfinance's history
    try:
        # yfinance returns tz-aware pandas timestamps; convert to UTC naive for storage
        df = yf.download(tickers=symbol, period="1d", interval="1m", progress=False, threads=False)
        if df.empty:
            logger.info("no data for %s", symbol)
            return
        # take last row
        last = df.iloc[-1]
        ts = last.name.to_pydatetime()
        doc = {
            "ticker": symbol.upper(),
            "timestamp": ts,
            "open": float(last["Open"]),
            "high": float(last["High"]),
            "low": float(last["Low"]),
            "close": float(last["Close"]),
            "volume": float(last["Volume"]),
            "fetched_at": datetime.utcnow(),
        }
        ticks_collection.insert_one(doc)
        logger.info("inserted tick %s @ %s", symbol, ts)
    except Exception as e:
        logger.exception("fetch error for %s: %s", symbol, e)

def scheduled_job():
    # get all watched tickers and fetch
    for t in tickers_collection.find({}, {"symbol": 1}):
        fetch_and_store_once(t["symbol"])

def start_scheduler(interval_seconds: int = 60):
    sched = BackgroundScheduler()
    sched.add_job(scheduled_job, 'interval', seconds=interval_seconds, next_run_time=datetime.utcnow())
    sched.start()
    logger.info("scheduler started (every %s seconds)", interval_seconds)
    return sched
