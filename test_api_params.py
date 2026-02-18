#!/usr/bin/env python3
"""
Test different API parameters to find BTC markets.
"""
import json
from kalshi_client import KalshiClient

def main():
    client = KalshiClient()

    print("=== Testing API Parameters ===\n")

    # Test 1: Get events with series_ticker filter
    print("Test 1: Get events by series ticker KXBTC15M")
    events = client.get_events(series_ticker="KXBTC15M", limit=10)
    if events:
        print(json.dumps(events, indent=2)[:500])
    print()

    # Test 2: Try different variations
    for ticker in ["KXBTC", "KXBTCD", "KXBTC15M", "KXBTCMINY", "KXBTCMAXY"]:
        print(f"Test: series_ticker={ticker}")
        events = client.get_events(series_ticker=ticker, limit=10)
        if events and events.get('events'):
            print(f"  ✓ Found {len(events['events'])} events")
            for e in events['events'][:3]:
                print(f"    - {e.get('event_ticker')}: {e.get('title')}")
        else:
            print(f"  ✗ No events found")
    print()

    # Test 3: Check if there's a way to get events by category
    print("Test 3: Checking event endpoint with minimal params")
    resp = client.get("/events", params={"limit": 200, "with_nested_markets": "true"})
    if resp.status_code == 200:
        data = resp.json()
        events = data.get('events', [])
        print(f"Total events: {len(events)}")

        # Find crypto-related
        crypto_events = [e for e in events if 'BTC' in e.get('series_ticker', '') or 'CRYPTO' in e.get('series_ticker', '')]
        print(f"Crypto events: {len(crypto_events)}")
        for e in crypto_events[:10]:
            print(f"  - {e.get('series_ticker')} / {e.get('event_ticker')}: {e.get('title')}")

if __name__ == "__main__":
    main()
