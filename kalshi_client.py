#!/usr/bin/env python3
"""
Kalshi API Client with proper authentication.
"""
import os
import time
import hashlib
import base64
import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend

class KalshiClient:
    def __init__(self, api_key_id=None, private_key_str=None):
        self.api_key_id = api_key_id or os.environ.get('KALSHI_API_KEY_ID')
        self.private_key_str = private_key_str or os.environ.get('KALSHI_API_KEY')
        self.base_url = "https://api.elections.kalshi.com/trade-api/v2"

        # Load private key
        if self.private_key_str:
            # Check if key is already in PEM format
            if not self.private_key_str.startswith('-----BEGIN'):
                # Add PEM headers and format with line breaks (64 chars per line)
                key_lines = [self.private_key_str[i:i+64] for i in range(0, len(self.private_key_str), 64)]
                formatted_key = '\n'.join(key_lines)
                # Try RSA PRIVATE KEY format
                pem_key = f"-----BEGIN RSA PRIVATE KEY-----\n{formatted_key}\n-----END RSA PRIVATE KEY-----"
            else:
                pem_key = self.private_key_str

            try:
                self.private_key = serialization.load_pem_private_key(
                    pem_key.encode(),
                    password=None,
                    backend=default_backend()
                )
            except Exception as e:
                print(f"Error loading private key: {e}")
                print(f"Key preview: {pem_key[:200]}...")
                raise
        else:
            self.private_key = None

    def _sign_request(self, timestamp, method, path):
        """Create signature for API request."""
        # Create message to sign: timestamp + method + path
        message = f"{timestamp}{method}{path}"

        # Sign with private key
        signature = self.private_key.sign(
            message.encode(),
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )

        # Base64 encode signature
        return base64.b64encode(signature).decode()

    def _get_headers(self, method, path):
        """Get headers with authentication."""
        timestamp = str(int(time.time() * 1000))
        signature = self._sign_request(timestamp, method, path)

        return {
            "KALSHI-ACCESS-KEY": self.api_key_id,
            "KALSHI-ACCESS-SIGNATURE": signature,
            "KALSHI-ACCESS-TIMESTAMP": timestamp,
            "Content-Type": "application/json"
        }

    def get(self, endpoint, params=None):
        """Make authenticated GET request."""
        url = f"{self.base_url}{endpoint}"
        path = endpoint
        if params:
            # Add query params to path for signature
            query = "&".join([f"{k}={v}" for k, v in params.items()])
            path = f"{endpoint}?{query}"

        headers = self._get_headers("GET", path)
        response = requests.get(url, headers=headers, params=params)

        if response.status_code != 200:
            print(f"Request failed: {response.status_code}")
            print(f"URL: {url}")
            print(f"Response: {response.text}")

        return response

    def get_events(self, series_ticker=None, status=None, limit=100):
        """Get events, optionally filtered."""
        params = {"limit": limit}
        if series_ticker:
            params["series_ticker"] = series_ticker
        if status:
            params["status"] = status

        response = self.get("/events", params)
        return response.json() if response.status_code == 200 else None

    def get_markets(self, event_ticker=None, status=None, limit=100):
        """Get markets, optionally filtered."""
        params = {"limit": limit}
        if event_ticker:
            params["event_ticker"] = event_ticker
        if status:
            params["status"] = status

        response = self.get("/markets", params)
        return response.json() if response.status_code == 200 else None

if __name__ == "__main__":
    # Test the client
    client = KalshiClient()

    print("=== Testing Kalshi API Client ===")
    print(f"API Key ID: {client.api_key_id}")
    print(f"Has private key: {client.private_key is not None}")
    print()

    # Try to get events
    print("Fetching events...")
    events = client.get_events(limit=5)

    if events:
        print(f"Success! Found {len(events.get('events', []))} events")
        print(events)
    else:
        print("Failed to fetch events")
