#!/usr/bin/env python3
"""
Analyze BTC prediction market data to answer research questions.

Research Questions:
Q1: Does BTC price follow patterns as Kalshi markets approach resolution?
Q2: Time to reach disparities (90/10, 80/20, 70/30, 60/40) in 15min markets?
Q3: Reversal frequency after reaching disparities (90/10, 80/20, 70/30)?
Q4: Average reversals per 15min up/down market?
Q5: How often do markets predict correctly >10min before resolution?
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dateutil import parser as dateparser

DATA_DIR = Path("data")


def load_data():
    """Load all collected data."""
    print("Loading data...")

    # Load markets
    with open(DATA_DIR / "kxbtc15m_markets.json") as f:
        markets_by_event = json.load(f)

    # Load BTC prices
    with open(DATA_DIR / "btc_spot_prices.json") as f:
        btc_prices_raw = json.load(f)

    # Convert BTC prices to DataFrame for easier lookup
    btc_df = pd.DataFrame(btc_prices_raw)
    btc_df['timestamp'] = pd.to_datetime(btc_df['timestamp'])
    btc_df = btc_df.set_index('timestamp').sort_index()

    print(f"  Markets: {len(markets_by_event)} events")
    print(f"  BTC prices: {len(btc_df)} data points")

    return markets_by_event, btc_df


def get_btc_price_at(btc_df, timestamp):
    """Get BTC price at a specific timestamp (nearest)."""
    if isinstance(timestamp, str):
        timestamp = dateparser.parse(timestamp)

    # Find nearest price
    idx = btc_df.index.get_indexer([timestamp], method='nearest')[0]
    return btc_df.iloc[idx]['price']


def analyze_market(event_ticker, event_data, market_data, btc_df):
    """Analyze a single 15-minute market."""

    # Extract key timestamps
    open_time = dateparser.parse(market_data['open_time'])
    close_time = dateparser.parse(market_data['close_time'])
    expiration_time = dateparser.parse(market_data.get('expected_expiration_time', market_data['expiration_time']))

    # Get expiration value (actual BTC price at resolution)
    expiration_value = float(market_data.get('expiration_value', 0))
    if expiration_value == 0:
        return None  # Market didn't settle properly

    # Get floor strike (reference price)
    floor_strike = float(market_data.get('floor_strike', 0))
    if floor_strike == 0:
        return None

    # Determine if YES won (BTC went up)
    btc_went_up = expiration_value > floor_strike

    # Get market's final prediction (last_price = YES probability in cents)
    final_prediction = market_data.get('last_price', 50)  # 0-100

    # Market predicted YES if >50
    market_predicted_up = final_prediction > 50

    # Was prediction correct?
    prediction_correct = market_predicted_up == btc_went_up

    return {
        'event_ticker': event_ticker,
        'open_time': open_time,
        'close_time': close_time,
        'expiration_time': expiration_time,
        'floor_strike': floor_strike,
        'expiration_value': expiration_value,
        'btc_went_up': btc_went_up,
        'price_change': expiration_value - floor_strike,
        'price_change_pct': ((expiration_value - floor_strike) / floor_strike) * 100,
        'final_prediction': final_prediction,
        'market_predicted_up': market_predicted_up,
        'prediction_correct': prediction_correct,
        'market_data': market_data
    }


def analyze_q1_price_patterns(analysis_df, btc_df):
    """
    Q1: Does BTC price follow patterns as Kalshi markets approach resolution?
    """
    print("\n" + "="*70)
    print("Q1: BTC Price Patterns Near Market Resolution")
    print("="*70)

    # Look at accuracy by time before close
    # Since we don't have historical orderbook data, we can only analyze
    # the final state vs actual outcome

    accuracy = (analysis_df['prediction_correct'].sum() / len(analysis_df)) * 100
    print(f"\nOverall market accuracy: {accuracy:.1f}%")

    # Analyze by confidence level
    analysis_df['confidence'] = analysis_df['final_prediction'].apply(
        lambda x: max(x, 100 - x)
    )

    confidence_bins = [50, 60, 70, 80, 90, 100]
    print("\nAccuracy by confidence level:")
    for i in range(len(confidence_bins) - 1):
        low, high = confidence_bins[i], confidence_bins[i+1]
        mask = (analysis_df['confidence'] >= low) & (analysis_df['confidence'] < high)
        subset = analysis_df[mask]

        if len(subset) > 0:
            acc = (subset['prediction_correct'].sum() / len(subset)) * 100
            print(f"  {low}-{high}%: {acc:.1f}% accurate ({len(subset)} markets)")

    # Analyze volatility patterns
    print("\n### Price Movement Analysis ###")
    print(f"Average price change: ${analysis_df['price_change'].mean():.2f}")
    print(f"Std dev: ${analysis_df['price_change'].std():.2f}")
    print(f"Up markets: {(analysis_df['btc_went_up'].sum() / len(analysis_df)) * 100:.1f}%")
    print(f"Down markets: {((~analysis_df['btc_went_up']).sum() / len(analysis_df)) * 100:.1f}%")


def analyze_q2_time_to_disparity(markets_by_event):
    """
    Q2: Time to reach disparities (90/10, 80/20, 70/30, 60/40) in 15min markets?

    NOTE: This requires historical orderbook data which we don't have.
    The API only returns current/final state.
    """
    print("\n" + "="*70)
    print("Q2: Time to Reach Price Disparities")
    print("="*70)

    print("\n❌ LIMITATION: Cannot answer this question with available data")
    print("\nReason: The Kalshi API does not provide historical orderbook snapshots.")
    print("We only have the final market state at settlement, not the price evolution.")
    print("\nTo answer this question, we would need:")
    print("  - Minute-by-minute orderbook snapshots")
    print("  - Or access to historical candlestick data for each market")
    print("  - Or web scraping of market charts")


def analyze_q3_reversals_after_disparity(markets_by_event):
    """
    Q3: Reversal frequency after reaching disparities (90/10, 80/20, 70/30)?

    Same limitation as Q2 - needs historical data.
    """
    print("\n" + "="*70)
    print("Q3: Reversal Frequency After Disparities")
    print("="*70)

    print("\n❌ LIMITATION: Cannot answer this question with available data")
    print("\nSame issue as Q2 - requires historical orderbook data to track:")
    print("  - When markets reached specific disparity levels")
    print("  - Whether prices reversed after reaching those levels")
    print("  - Frequency and magnitude of reversals")


def analyze_q4_average_reversals(markets_by_event):
    """
    Q4: Average reversals per 15min up/down market?

    Same limitation - needs historical data.
    """
    print("\n" + "="*70)
    print("Q4: Average Reversals Per Market")
    print("="*70)

    print("\n❌ LIMITATION: Cannot answer this question with available data")
    print("\nRequires historical orderbook to count price direction changes.")


def analyze_q5_early_prediction(analysis_df):
    """
    Q5: How often do markets predict correctly >10min before resolution?

    We can approximate this by looking at markets that closed early,
    but we don't have data from 10 minutes before close.
    """
    print("\n" + "="*70)
    print("Q5: Early Prediction Accuracy (>10min before resolution)")
    print("="*70)

    print("\n⚠️  PARTIAL DATA: We only have final state, not 10min-before state")
    print("\nHowever, we can analyze:")

    # Look at markets that closed vs stayed open
    analysis_df['minutes_open'] = (
        (analysis_df['close_time'] - analysis_df['open_time']).dt.total_seconds() / 60
    )

    # Markets that closed early might indicate strong conviction
    early_close = analysis_df[analysis_df['minutes_open'] < 14]
    regular_close = analysis_df[analysis_df['minutes_open'] >= 14]

    print(f"\nMarkets that closed early (<14min): {len(early_close)}")
    if len(early_close) > 0:
        print(f"  Accuracy: {(early_close['prediction_correct'].sum() / len(early_close)) * 100:.1f}%")

    print(f"\nMarkets that ran full duration: {len(regular_close)}")
    if len(regular_close) > 0:
        print(f"  Accuracy: {(regular_close['prediction_correct'].sum() / len(regular_close)) * 100:.1f}%")


def generate_summary_stats(analysis_df):
    """Generate overall summary statistics."""
    print("\n" + "="*70)
    print("SUMMARY STATISTICS")
    print("="*70)

    print(f"\nTotal markets analyzed: {len(analysis_df)}")
    print(f"Date range: {analysis_df['open_time'].min().date()} to {analysis_df['open_time'].max().date()}")

    print(f"\n### Market Outcomes ###")
    print(f"BTC went up: {analysis_df['btc_went_up'].sum()} ({(analysis_df['btc_went_up'].sum()/len(analysis_df)*100):.1f}%)")
    print(f"BTC went down: {(~analysis_df['btc_went_up']).sum()} ({((~analysis_df['btc_went_up']).sum()/len(analysis_df)*100):.1f}%)")

    print(f"\n### Prediction Accuracy ###")
    print(f"Correct predictions: {analysis_df['prediction_correct'].sum()}")
    print(f"Incorrect predictions: {(~analysis_df['prediction_correct']).sum()}")
    print(f"Overall accuracy: {(analysis_df['prediction_correct'].sum()/len(analysis_df)*100):.1f}%")

    print(f"\n### Price Movements ###")
    print(f"Mean price change: ${analysis_df['price_change'].mean():.2f}")
    print(f"Median price change: ${analysis_df['price_change'].median():.2f}")
    print(f"Std dev: ${analysis_df['price_change'].std():.2f}")
    print(f"Max up move: ${analysis_df['price_change'].max():.2f}")
    print(f"Max down move: ${analysis_df['price_change'].min():.2f}")


def main():
    print("="*70)
    print("BTC PREDICTION MARKET ANALYSIS")
    print("Feb 10-17, 2026")
    print("="*70)

    # Load data
    markets_by_event, btc_df = load_data()

    # Analyze each market
    print("\nAnalyzing individual markets...")
    analyses = []

    for event_ticker, event_data in markets_by_event.items():
        market_data = event_data['markets'][0]  # Each event has 1 market
        analysis = analyze_market(event_ticker, event_data['event'], market_data, btc_df)

        if analysis:
            analyses.append(analysis)

    analysis_df = pd.DataFrame(analyses)
    print(f"Successfully analyzed {len(analysis_df)} markets")

    # Save processed analysis
    output_file = DATA_DIR / "analysis_results.json"
    analysis_df.to_json(output_file, orient='records', date_format='iso', indent=2)
    print(f"Saved analysis to {output_file}")

    # Answer research questions
    generate_summary_stats(analysis_df)
    analyze_q1_price_patterns(analysis_df, btc_df)
    analyze_q2_time_to_disparity(markets_by_event)
    analyze_q3_reversals_after_disparity(markets_by_event)
    analyze_q4_average_reversals(markets_by_event)
    analyze_q5_early_prediction(analysis_df)

    print("\n" + "="*70)
    print("ANALYSIS COMPLETE")
    print("="*70)


if __name__ == "__main__":
    main()
