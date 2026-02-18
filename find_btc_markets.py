#!/usr/bin/env python3
"""
Find BTC-related markets on Kalshi.
"""
import json
from kalshi_client import KalshiClient

def main():
    client = KalshiClient()

    print("=== Searching for BTC Markets ===\n")

    # Search for BTC events
    print("1. Searching for BTC events...")
    events = client.get_events(series_ticker="BTC", limit=200)

    if events and 'events' in events:
        print(f"Found {len(events['events'])} BTC events\n")

        # Save events
        with open('btc_events.json', 'w') as f:
            json.dump(events, f, indent=2)

        # Show event tickers
        print("Event tickers:")
        for event in events['events']:
            ticker = event.get('event_ticker', 'N/A')
            title = event.get('title', 'N/A')
            sub_title = event.get('sub_title', 'N/A')
            print(f"  {ticker}: {title} - {sub_title}")

        # Get markets for each event
        print("\n2. Fetching markets for each event...")
        all_markets = []

        for event in events['events'][:10]:  # First 10 for now
            ticker = event.get('event_ticker')
            print(f"\n  Event: {ticker}")

            markets = client.get_markets(event_ticker=ticker, limit=200)
            if markets and 'markets' in markets:
                market_count = len(markets['markets'])
                print(f"    Found {market_count} markets")

                for market in markets['markets'][:3]:  # Show first 3
                    print(f"      - {market.get('ticker')}: {market.get('subtitle')}")

                all_markets.extend(markets['markets'])

        # Save all markets
        with open('btc_markets.json', 'w') as f:
            json.dump(all_markets, f, indent=2)

        print(f"\n3. Summary:")
        print(f"   Total events: {len(events['events'])}")
        print(f"   Total markets: {len(all_markets)}")
        print(f"   Saved to: btc_events.json, btc_markets.json")

    else:
        print("No BTC events found")
        print(events)

if __name__ == "__main__":
    main()
