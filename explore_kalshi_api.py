#!/usr/bin/env python3
"""
Explore Kalshi API to find BTC-related markets.
"""
import os
import requests
import json
from datetime import datetime, timezone

# Kalshi API configuration
API_KEY_ID = os.environ.get('KALSHI_API_KEY_ID')
API_KEY = os.environ.get('KALSHI_API_KEY')
BASE_URL = "https://trading-api.kalshi.com/trade-api/v2"

def get_token():
    """Authenticate and get token using email/password."""
    url = f"{BASE_URL}/login"
    payload = {
        "email": API_KEY_ID,
        "password": API_KEY
    }

    print(f"Attempting login to: {url}")
    print(f"With email: {API_KEY_ID[:10]}..." if API_KEY_ID else "No API_KEY_ID")

    response = requests.post(url, json=payload)
    if response.status_code == 200:
        data = response.json()
        print(f"Login response: {data}")
        return data.get('token')
    else:
        print(f"Authentication failed: {response.status_code}")
        print(f"Response: {response.text}")
        return None

def search_tickers(token, query="BTC"):
    """Search for tickers matching query."""
    url = f"{BASE_URL}/events"
    headers = {"Authorization": f"Bearer {token}"}
    params = {"series_ticker": query, "status": "open"}

    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Search failed: {response.status_code}")
        print(response.text)
        return None

def get_markets_for_ticker(token, ticker):
    """Get markets for a specific ticker."""
    url = f"{BASE_URL}/markets"
    headers = {"Authorization": f"Bearer {token}"}
    params = {"event_ticker": ticker, "limit": 100}

    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Markets fetch failed: {response.status_code}")
        print(response.text)
        return None

def main():
    print("=== Kalshi API Explorer ===")
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print()

    # Check credentials
    if not API_KEY_ID or not API_KEY:
        print("ERROR: Missing KALSHI_API_KEY_ID or KALSHI_API_KEY environment variables")
        return

    print("Authenticating...")
    token = get_token()
    if not token:
        return
    print("Authentication successful!")
    print()

    # Search for BTC-related events
    print("Searching for BTC-related events...")
    events = search_tickers(token, "BTC")

    if events and 'events' in events:
        print(f"Found {len(events['events'])} BTC events")
        print()

        for event in events['events'][:10]:  # Show first 10
            print(f"Event: {event.get('event_ticker', 'N/A')}")
            print(f"  Title: {event.get('title', 'N/A')}")
            print(f"  Category: {event.get('category', 'N/A')}")
            print(f"  Series: {event.get('series_ticker', 'N/A')}")
            print()

        # Save full results
        with open('/home/ariana/project/kalshi_events_raw.json', 'w') as f:
            json.dump(events, f, indent=2)
        print(f"Saved full event data to kalshi_events_raw.json")
    else:
        print("No events found or error occurred")
        print(events)

if __name__ == "__main__":
    main()
