#!/usr/bin/env python3
"""
Fetch BTC spot price data for Feb 10-17, 2026.

Uses CoinGecko API to get minute-level historical prices.
"""

import json
import time
import requests
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path("data")
TARGET_START = datetime(2026, 2, 10, tzinfo=timezone.utc)
TARGET_END = datetime(2026, 2, 17, 23, 59, 59, tzinfo=timezone.utc)


def fetch_coingecko_historical_data():
    """
    Fetch BTC price data from CoinGecko.

    Note: CoinGecko's free API has limitations:
    - /coins/{id}/market_chart endpoint gives data in intervals
    - For date ranges, granularity is automatic based on range
    - Max 365 days with automatic granularity
    """

    # Convert to unix timestamps
    from_ts = int(TARGET_START.timestamp())
    to_ts = int(TARGET_END.timestamp())

    url = "https://api.coingecko.com/api/v3/coins/bitcoin/market_chart/range"
    params = {
        'vs_currency': 'usd',
        'from': from_ts,
        'to': to_ts
    }

    print(f"Fetching BTC price data from CoinGecko...")
    print(f"Date range: {TARGET_START} to {TARGET_END}")

    try:
        response = requests.get(url, params=params, timeout=30)

        if response.status_code == 200:
            data = response.json()

            # Data format: {"prices": [[timestamp_ms, price], ...]}
            prices = data.get('prices', [])

            print(f"✅ Fetched {len(prices)} price data points")

            # Convert to more usable format
            price_data = []
            for ts_ms, price in prices:
                dt = datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc)
                price_data.append({
                    'timestamp': dt.isoformat(),
                    'timestamp_ms': ts_ms,
                    'price': price
                })

            # Save
            output_file = DATA_DIR / "btc_spot_prices.json"
            with open(output_file, 'w') as f:
                json.dump(price_data, f, indent=2)

            print(f"💾 Saved to {output_file}")

            # Print sample
            if price_data:
                print(f"\nSample prices:")
                print(f"  First: {price_data[0]['timestamp']}: ${price_data[0]['price']:,.2f}")
                print(f"  Last:  {price_data[-1]['timestamp']}: ${price_data[-1]['price']:,.2f}")

            return price_data

        elif response.status_code == 429:
            print("❌ Rate limited by CoinGecko")
            print("Consider using a different data source or waiting")
            return None
        else:
            print(f"❌ Error {response.status_code}: {response.text}")
            return None

    except Exception as e:
        print(f"❌ Exception: {e}")
        return None


def try_alternative_sources():
    """
    Try alternative data sources if CoinGecko fails.
    """
    print("\n=== Trying Alternative Sources ===\n")

    # Option 1: Binance public API
    print("1. Trying Binance API...")
    try:
        # Binance uses 1-minute klines
        from_ts = int(TARGET_START.timestamp() * 1000)
        to_ts = int(TARGET_END.timestamp() * 1000)

        url = "https://api.binance.com/api/v3/klines"

        all_data = []
        current_start = from_ts

        # Binance limits to 1000 candles per request
        # For 8 days at 1-minute intervals: 8*24*60 = 11,520 candles
        # Need multiple requests

        while current_start < to_ts:
            params = {
                'symbol': 'BTCUSDT',
                'interval': '1m',
                'startTime': current_start,
                'endTime': min(current_start + (1000 * 60 * 1000), to_ts),  # 1000 minutes
                'limit': 1000
            }

            response = requests.get(url, params=params, timeout=30)

            if response.status_code != 200:
                print(f"  ❌ Binance error {response.status_code}")
                break

            klines = response.json()
            if not klines:
                break

            for kline in klines:
                # Kline format: [open_time, open, high, low, close, volume, ...]
                dt = datetime.fromtimestamp(kline[0] / 1000, tz=timezone.utc)
                all_data.append({
                    'timestamp': dt.isoformat(),
                    'timestamp_ms': kline[0],
                    'price': float(kline[4])  # close price
                })

            current_start = klines[-1][0] + 60000  # Move to next minute
            print(f"  Fetched {len(klines)} candles, now at {datetime.fromtimestamp(current_start/1000, tz=timezone.utc).date()}")

            time.sleep(0.5)  # Rate limit courtesy

        if all_data:
            print(f"  ✅ Fetched {len(all_data)} data points from Binance")

            output_file = DATA_DIR / "btc_spot_prices.json"
            with open(output_file, 'w') as f:
                json.dump(all_data, f, indent=2)

            print(f"  💾 Saved to {output_file}")
            return all_data

    except Exception as e:
        print(f"  ❌ Binance exception: {e}")

    return None


def main():
    print("=== BTC Spot Price Data Collection ===\n")

    # Check if already exists
    output_file = DATA_DIR / "btc_spot_prices.json"
    if output_file.exists():
        print(f"Price data already exists: {output_file}")
        with open(output_file) as f:
            data = json.load(f)
        print(f"Loaded {len(data)} existing data points")
        return data

    # Try CoinGecko first (simpler API)
    data = fetch_coingecko_historical_data()

    # If failed, try alternatives
    if not data:
        data = try_alternative_sources()

    if data:
        print("\n✅ BTC price data collection complete!")
    else:
        print("\n❌ Failed to collect BTC price data")
        print("Manual options:")
        print("1. Use CoinGecko Pro API with API key")
        print("2. Download CSV from CoinMarketCap")
        print("3. Use exchange API (Kraken, Coinbase, etc.)")

    return data


if __name__ == "__main__":
    main()
