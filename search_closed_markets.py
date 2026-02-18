#!/usr/bin/env python3
"""
Search for closed/settled BTC markets.
"""
import json
from kalshi_client import KalshiClient

def main():
    client = KalshiClient()

    print("=== Searching for Closed/Settled Markets ===\n")

    # Try to get closed markets (which would include historical BTC markets)
    for status in ["closed", "settled", "finalized"]:
        print(f"Searching markets with status: {status}")
        markets = client.get_markets(status=status, limit=100)

        if markets and 'markets' in markets:
            found = len(markets['markets'])
            print(f"  Found {found} markets")

            if found > 0:
                # Look for BTC-related markets
                btc_markets = []
                for market in markets['markets']:
                    ticker = market.get('ticker', '')
                    subtitle = market.get('subtitle', '')
                    title = market.get('title', '')

                    # Check if BTC related
                    text = f"{ticker} {subtitle} {title}".lower()
                    if any(keyword in text for keyword in ['bitcoin', 'btc']):
                        btc_markets.append(market)
                        print(f"    ✓ {ticker}: {subtitle}")

                if btc_markets:
                    with open(f'{status}_btc_markets.json', 'w') as f:
                        json.dump(btc_markets, f, indent=2)
                    print(f"  Saved {len(btc_markets)} BTC markets to {status}_btc_markets.json")
                else:
                    print(f"  No BTC markets found in {status} markets")
                    # Show sample of what we found
                    print(f"  Sample markets:")
                    for market in markets['markets'][:5]:
                        print(f"    {market.get('ticker')}: {market.get('subtitle')}")
        print()

if __name__ == "__main__":
    main()
