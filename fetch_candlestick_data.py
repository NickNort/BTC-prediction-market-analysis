#!/usr/bin/env python3
"""
Fetch historical BTC market data using efficient candlestick API.
"""
import json
import time
from datetime import datetime, timezone, timedelta
from kalshi_client import KalshiClient

def fetch_candlesticks_batch(client, tickers, start_ts, end_ts, period_interval=1):
    """
    Fetch candlesticks for multiple tickers using batch endpoint.
    period_interval: 1 (1min), 60 (1hour), 1440 (1day)
    """
    # Batch API can handle up to 100 tickers
    results = {}

    for i in range(0, len(tickers), 100):
        batch = tickers[i:i+100]
        ticker_param = ",".join(batch)

        params = {
            "market_tickers": ticker_param,
            "start_ts": start_ts,
            "end_ts": end_ts,
            "period_interval": period_interval
        }

        print(f"  Fetching batch {i//100 + 1} ({len(batch)} tickers)...")
        response = client.get("/markets/candlesticks", params)

        if response.status_code == 200:
            data = response.json()
            # Response format: {"candlesticks": {"TICKER1": [...], "TICKER2": [...]}}
            if 'candlesticks' in data:
                results.update(data['candlesticks'])
                print(f"    Got {len(data['candlesticks'])} markets' candlesticks")
            else:
                print(f"    Response: {data}")
        elif response.status_code == 429:
            print(f"    Rate limited, waiting 5s...")
            time.sleep(5)
            # Retry once
            response = client.get("/markets/candlesticks", params)
            if response.status_code == 200:
                data = response.json()
                if 'candlesticks' in data:
                    results.update(data['candlesticks'])
        else:
            print(f"    Failed: {response.status_code}")

        # Be nice to API
        time.sleep(0.5)

    return results

def main():
    client = KalshiClient()

    print("=== Fetching BTC Market Candlestick Data ===\n")

    # Date range: Feb 10-17, 2026
    start_date = datetime(2026, 2, 10, 0, 0, 0, tzinfo=timezone.utc)
    end_date = datetime(2026, 2, 18, 0, 0, 0, tzinfo=timezone.utc)

    start_ts = int(start_date.timestamp())
    end_ts = int(end_date.timestamp())

    print(f"Period: {start_date.isoformat()} to {end_date.isoformat()}")
    print(f"Timestamps: {start_ts} to {end_ts}\n")

    # Strategy: Get a sample of markets first to understand structure
    print("Step 1: Sampling recent markets to get tickers\n")

    # Get some recent events to extract market tickers
    for series_ticker in ["KXBTC15M", "KXBTC", "KXBTCD"]:
        print(f"Series: {series_ticker}")

        # Get events
        events_response = client.get("/events", params={"series_ticker": series_ticker, "limit": 50})
        if events_response.status_code != 200:
            print(f"  Failed to get events")
            continue

        events = events_response.json().get('events', [])
        print(f"  Found {len(events)} recent events")

        # Filter for our date range
        relevant_events = []
        for event in events:
            strike_date_str = event.get('strike_date', '')
            if not strike_date_str:
                continue

            strike_date = datetime.fromisoformat(strike_date_str.replace('Z', '+00:00'))
            if start_date <= strike_date <= end_date:
                relevant_events.append(event)

        print(f"  Events in date range: {len(relevant_events)}")

        if len(relevant_events) == 0:
            print(f"  No events in target date range, skipping candlestick fetch")
            continue

        # Get markets for first few events to see structure
        sample_tickers = []
        for event in relevant_events[:10]:  # Sample first 10
            event_ticker = event.get('event_ticker')
            resp = client.get("/markets", params={"event_ticker": event_ticker, "limit": 50})
            if resp.status_code == 200:
                markets = resp.json().get('markets', [])
                for m in markets:
                    sample_tickers.append(m['ticker'])
            time.sleep(0.3)  # Rate limit protection

        print(f"  Sampled {len(sample_tickers)} market tickers")

        if len(sample_tickers) > 0:
            # Try batch candlestick fetch
            print(f"\n  Fetching 1-minute candlesticks for sample...")
            candlesticks = fetch_candlesticks_batch(
                client,
                sample_tickers[:20],  # Start with first 20
                start_ts,
                end_ts,
                period_interval=1  # 1-minute intervals
            )

            # Save sample
            filename = f"sample_{series_ticker.lower()}_candlesticks.json"
            with open(filename, 'w') as f:
                json.dump({
                    'series': series_ticker,
                    'tickers': sample_tickers[:20],
                    'candlesticks': candlesticks,
                    'start_ts': start_ts,
                    'end_ts': end_ts
                }, f, indent=2)
            print(f"  Saved to {filename}")

        print()

    print("\nDone! Check the sample files to verify data structure.")
    print("If successful, can scale up to fetch all markets.")

if __name__ == "__main__":
    main()
