#!/usr/bin/env python3
"""
Fetch historical Kalshi BTC market data for Feb 10-17, 2026.
"""
import json
from datetime import datetime, timezone
from kalshi_client import KalshiClient

def fetch_events_for_period(client, series_ticker, start_date, end_date):
    """Fetch events for a specific ticker and date range."""
    print(f"\nFetching {series_ticker} events...")

    # Get all events for this ticker
    all_events = []
    cursor = None

    while True:
        params = {"series_ticker": series_ticker, "limit": 200}
        if cursor:
            params["cursor"] = cursor

        response = client.get("/events", params)
        if response.status_code != 200:
            print(f"Failed to fetch events: {response.status_code}")
            break

        data = response.json()
        events = data.get('events', [])
        all_events.extend(events)

        cursor = data.get('cursor')
        if not cursor or len(events) == 0:
            break

    print(f"  Total events fetched: {len(all_events)}")

    # Filter by date range
    filtered_events = []
    for event in all_events:
        strike_date_str = event.get('strike_date', '')
        if not strike_date_str:
            continue

        # Parse strike date
        strike_date = datetime.fromisoformat(strike_date_str.replace('Z', '+00:00'))

        # Check if in range
        if start_date <= strike_date <= end_date:
            filtered_events.append(event)

    print(f"  Events in date range: {len(filtered_events)}")
    return filtered_events

def fetch_markets_for_events(client, events):
    """Fetch all markets for given events."""
    all_markets = []

    for event in events:
        event_ticker = event.get('event_ticker')
        print(f"    Fetching markets for {event_ticker}...", end='')

        response = client.get("/markets", params={"event_ticker": event_ticker, "limit": 200})
        if response.status_code == 200:
            data = response.json()
            markets = data.get('markets', [])
            all_markets.extend(markets)
            print(f" {len(markets)} markets")
        else:
            print(f" FAILED ({response.status_code})")

    return all_markets

def main():
    client = KalshiClient()

    print("=== Fetching Historical BTC Market Data ===")
    print("Period: February 10-17, 2026\n")

    # Define date range
    start_date = datetime(2026, 2, 10, 0, 0, 0, tzinfo=timezone.utc)
    end_date = datetime(2026, 2, 18, 0, 0, 0, tzinfo=timezone.utc)

    print(f"Start: {start_date.isoformat()}")
    print(f"End: {end_date.isoformat()}")

    # Fetch for each series
    series = {
        'KXBTC15M': '15-minute up/down markets',
        'KXBTC': 'Hourly price range markets',
        'KXBTCD': 'Hourly price markets'
    }

    results = {}

    for ticker, description in series.items():
        print(f"\n{'='*60}")
        print(f"Series: {ticker} ({description})")
        print('='*60)

        # Fetch events
        events = fetch_events_for_period(client, ticker, start_date, end_date)
        results[ticker] = {'events': events, 'markets': []}

        # Fetch markets for each event
        if events:
            print(f"\n  Fetching markets...")
            markets = fetch_markets_for_events(client, events)
            results[ticker]['markets'] = markets
            print(f"  Total markets fetched: {len(markets)}")

    # Save results
    print(f"\n{'='*60}")
    print("Saving results...")

    for ticker, data in results.items():
        # Save events
        filename = f"historical_{ticker.lower()}_events.json"
        with open(filename, 'w') as f:
            json.dump(data['events'], f, indent=2)
        print(f"  {filename}: {len(data['events'])} events")

        # Save markets
        filename = f"historical_{ticker.lower()}_markets.json"
        with open(filename, 'w') as f:
            json.dump(data['markets'], f, indent=2)
        print(f"  {filename}: {len(data['markets'])} markets")

    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print('='*60)
    total_events = sum(len(d['events']) for d in results.values())
    total_markets = sum(len(d['markets']) for d in results.values())
    print(f"Total events: {total_events}")
    print(f"Total markets: {total_markets}")

if __name__ == "__main__":
    main()
