#!/usr/bin/env python3
"""
Search for crypto/bitcoin markets on Kalshi.
"""
import json
from kalshi_client import KalshiClient

def main():
    client = KalshiClient()

    print("=== Searching for Crypto Markets ===\n")

    # Try different search terms
    search_terms = ["BTC", "BITCOIN", "CRYPTO", ""]  # Empty string to get all

    for term in search_terms:
        print(f"Searching for: '{term or 'ALL EVENTS'}'")
        if term:
            events = client.get_events(series_ticker=term, limit=50)
        else:
            events = client.get_events(limit=100)

        if events and 'events' in events:
            found = len(events['events'])
            print(f"  Found {found} events")

            if found > 0:
                print("  Event tickers:")
                for event in events['events'][:20]:
                    ticker = event.get('event_ticker', 'N/A')
                    series = event.get('series_ticker', 'N/A')
                    title = event.get('title', 'N/A')
                    # Check if bitcoin related
                    if any(keyword in title.lower() for keyword in ['bitcoin', 'btc', 'crypto']):
                        print(f"    ✓ {series} / {ticker}: {title}")
                    elif term == "":
                        # Only show first few for "all"
                        if events['events'].index(event) < 10:
                            print(f"      {series} / {ticker}: {title}")

                if term == "":
                    # Save all events for analysis
                    with open('all_events.json', 'w') as f:
                        json.dump(events, f, indent=2)
                    print(f"  Saved to all_events.json")
        print()

if __name__ == "__main__":
    main()
