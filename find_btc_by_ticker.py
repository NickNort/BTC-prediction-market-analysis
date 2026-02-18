#!/usr/bin/env python3
"""
Find BTC markets by specific ticker patterns.
"""
import json
from kalshi_client import KalshiClient

def main():
    client = KalshiClient()

    print("=== Finding BTC Markets by Ticker Pattern ===\n")

    # Known BTC ticker patterns from web search
    ticker_patterns = ["KXBTC", "BTC"]

    # Get all open markets and search
    print("Fetching all open markets...")
    markets = client.get_markets(status="open", limit=1000)

    if markets and 'markets' in markets:
        all_markets = markets['markets']
        print(f"Total open markets: {len(all_markets)}\n")

        # Find BTC markets
        btc_markets = []
        for market in all_markets:
            ticker = market.get('ticker', '')
            if any(pattern.lower() in ticker.lower() for pattern in ticker_patterns):
                btc_markets.append(market)

        print(f"Found {len(btc_markets)} BTC markets:\n")

        # Group by series/event
        events = {}
        for market in btc_markets:
            event_ticker = market.get('event_ticker', 'unknown')
            if event_ticker not in events:
                events[event_ticker] = []
            events[event_ticker].append(market)

        for event_ticker, event_markets in events.items():
            print(f"Event: {event_ticker} ({len(event_markets)} markets)")
            for market in event_markets[:5]:  # Show first 5
                ticker = market.get('ticker', 'N/A')
                subtitle = market.get('subtitle', 'N/A')
                yes_bid = market.get('yes_bid', 'N/A')
                yes_ask = market.get('yes_ask', 'N/A')
                print(f"  - {ticker}")
                print(f"      {subtitle}")
                print(f"      Bid: {yes_bid}, Ask: {yes_ask}")
            if len(event_markets) > 5:
                print(f"  ... and {len(event_markets) - 5} more")
            print()

        # Save BTC markets
        with open('btc_markets_found.json', 'w') as f:
            json.dump(btc_markets, f, indent=2)
        print(f"Saved {len(btc_markets)} BTC markets to btc_markets_found.json")

        # Identify 15-min vs hourly markets
        min15_markets = [m for m in btc_markets if '15m' in m.get('ticker', '').lower() or '15 min' in m.get('subtitle', '').lower()]
        hourly_markets = [m for m in btc_markets if 'hour' in m.get('subtitle', '').lower() or 'hour' in m.get('title', '').lower()]

        print(f"\n15-minute markets: {len(min15_markets)}")
        print(f"Hourly markets: {len(hourly_markets)}")

    else:
        print("Failed to fetch markets")

if __name__ == "__main__":
    main()
