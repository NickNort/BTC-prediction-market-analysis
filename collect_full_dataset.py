#!/usr/bin/env python3
"""
Systematic data collection for BTC prediction markets (Feb 10-17, 2026).

Fetches:
1. All KXBTC15M events (15-minute markets)
2. Market details for each event
3. Candlestick data where available

Handles rate limits with exponential backoff.
Saves progress incrementally to resume on failure.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from dateutil import parser
from kalshi_client import KalshiClient

# Configuration
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

TARGET_START = datetime(2026, 2, 10)
TARGET_END = datetime(2026, 2, 17, 23, 59, 59)

# Rate limiting
MAX_RETRIES = 5
INITIAL_BACKOFF = 2  # seconds
MAX_BACKOFF = 60  # seconds


class DataCollector:
    def __init__(self):
        self.client = KalshiClient()
        self.stats = {
            'events_collected': 0,
            'markets_collected': 0,
            'rate_limit_hits': 0,
            'errors': 0
        }

    def fetch_with_retry(self, fetch_func, *args, **kwargs):
        """Execute fetch with exponential backoff on rate limits."""
        backoff = INITIAL_BACKOFF

        for attempt in range(MAX_RETRIES):
            try:
                response = fetch_func(*args, **kwargs)

                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 429:
                    self.stats['rate_limit_hits'] += 1
                    print(f"Rate limit hit (attempt {attempt + 1}/{MAX_RETRIES}), backing off {backoff}s...")
                    time.sleep(backoff)
                    backoff = min(backoff * 2, MAX_BACKOFF)
                else:
                    print(f"Error {response.status_code}: {response.text}")
                    self.stats['errors'] += 1
                    return None

            except Exception as e:
                print(f"Exception on attempt {attempt + 1}: {e}")
                self.stats['errors'] += 1
                if attempt < MAX_RETRIES - 1:
                    time.sleep(backoff)
                    backoff = min(backoff * 2, MAX_BACKOFF)

        return None

    def collect_events(self):
        """Collect all KXBTC15M events in target date range."""
        print("=== Phase 1: Collecting KXBTC15M Events ===\n")

        events_file = DATA_DIR / "kxbtc15m_events.json"

        # Check if already collected
        if events_file.exists():
            print(f"Events already collected: {events_file}")
            with open(events_file) as f:
                events = json.load(f)
            print(f"Loaded {len(events)} events from cache")
            return events

        all_events = []
        cursor = None
        page = 0

        while True:
            params = {
                'series_ticker': 'KXBTC15M',
                'status': 'settled',
                'limit': 200
            }
            if cursor:
                params['cursor'] = cursor

            print(f"Fetching page {page}...")
            data = self.fetch_with_retry(self.client.get, '/events', params)

            if not data:
                print("Failed to fetch page, stopping.")
                break

            events = data.get('events', [])
            if not events:
                print("No more events.")
                break

            all_events.extend(events)

            # Check if we've gone past target range
            earliest = events[-1]
            earliest_date = parser.parse(earliest['strike_date'])

            print(f"  Page {page}: {len(events)} events, earliest: {earliest_date.date()}")

            if earliest_date.replace(tzinfo=None) < TARGET_START:
                print(f"  Reached before target start date, stopping.")
                break

            cursor = data.get('cursor')
            if not cursor:
                print("No more pages.")
                break

            page += 1
            time.sleep(0.5)  # Rate limit courtesy

        # Filter to target range
        filtered_events = []
        for event in all_events:
            event_date = parser.parse(event['strike_date'])
            target_start_aware = TARGET_START.replace(tzinfo=event_date.tzinfo)
            target_end_aware = TARGET_END.replace(tzinfo=event_date.tzinfo)

            if target_start_aware <= event_date <= target_end_aware:
                filtered_events.append(event)

        print(f"\n✅ Collected {len(all_events)} total events")
        print(f"✅ {len(filtered_events)} events in Feb 10-17 range")

        # Save
        with open(events_file, 'w') as f:
            json.dump(filtered_events, f, indent=2)

        self.stats['events_collected'] = len(filtered_events)
        return filtered_events

    def collect_markets_for_events(self, events):
        """Collect market details for each event."""
        print("\n=== Phase 2: Collecting Markets for Each Event ===\n")

        markets_file = DATA_DIR / "kxbtc15m_markets.json"

        # Load existing progress
        markets_by_event = {}
        if markets_file.exists():
            with open(markets_file) as f:
                markets_by_event = json.load(f)
            print(f"Resuming: {len(markets_by_event)} events already processed")

        for i, event in enumerate(events):
            event_ticker = event['event_ticker']

            # Skip if already collected
            if event_ticker in markets_by_event:
                continue

            print(f"[{i+1}/{len(events)}] Fetching markets for {event_ticker}...")

            params = {
                'event_ticker': event_ticker,
                'limit': 100
            }

            data = self.fetch_with_retry(self.client.get, '/markets', params)

            if data:
                markets = data.get('markets', [])
                markets_by_event[event_ticker] = {
                    'event': event,
                    'markets': markets
                }
                print(f"  ✅ {len(markets)} markets")
                self.stats['markets_collected'] += len(markets)

                # Save progress every 10 events
                if (i + 1) % 10 == 0:
                    with open(markets_file, 'w') as f:
                        json.dump(markets_by_event, f, indent=2)
                    print(f"  💾 Progress saved ({len(markets_by_event)} events)")
            else:
                print(f"  ❌ Failed to fetch markets")

            time.sleep(0.3)  # Rate limit courtesy

        # Final save
        with open(markets_file, 'w') as f:
            json.dump(markets_by_event, f, indent=2)

        print(f"\n✅ Collected markets for {len(markets_by_event)} events")
        return markets_by_event

    def print_summary(self):
        """Print collection statistics."""
        print("\n" + "="*50)
        print("DATA COLLECTION SUMMARY")
        print("="*50)
        print(f"Events collected: {self.stats['events_collected']}")
        print(f"Markets collected: {self.stats['markets_collected']}")
        print(f"Rate limit hits: {self.stats['rate_limit_hits']}")
        print(f"Errors: {self.stats['errors']}")
        print(f"\nData saved to: {DATA_DIR.absolute()}")
        print("="*50)


def main():
    collector = DataCollector()

    # Phase 1: Collect events
    events = collector.collect_events()

    # Phase 2: Collect markets
    markets_by_event = collector.collect_markets_for_events(events)

    # Summary
    collector.print_summary()

    print("\n✅ Data collection complete!")
    print("\nNext steps:")
    print("1. Fetch BTC spot price data (external API)")
    print("2. Analyze collected data")
    print("3. Answer research questions")


if __name__ == "__main__":
    main()
