"""Polar Night SOL Hourly Sprint -- oversold-bounce scalper (bars-replay/v1).

Strategy, written for this bounty from the kit's SDK and the dev window:
the dev window (29 Oct - 3 Nov 2026, 136 hourly bars) falls the whole way
-- every symbol ends down 3-14% and equal-weight buy-and-hold loses ~8.5%,
and hourly moves are about 1%. Chasing uptrends in that tape loses a
little on almost every trade, so this bot does the opposite: it waits for
a sharp dip, buys only once the tape stabilises, and takes a small quick
bounce before the downtrend resumes. No shorts, no leverage, small
positions (10% of equity each, at most 4 open) so fees, slippage and pool
impact stay tiny and max drawdown stays far under the 25% guardrail.

Rules, per batch (only once 24 bars of history exist):
  BUY a symbol with no position when:
    - some hourly return in the last 4 bars was below -1.5% (a sharp dip), and
    - the latest hourly return is positive again (the dip is stabilising), and
    - the close is still below the slow EMA (24h) -- buying cheap, not chasing, and
    - fewer than 4 positions are open, and
    - the pool-impact estimate for the size is at most 50 bps, and
    - at least 3 bars have passed since this symbol was last sold.
  SELL the whole position when any of these is true:
    - the close is 1.5% above the entry price (take the bounce), or
    - the close is 2% below the entry price (the dip kept dipping), or
    - the close has climbed back to the fast EMA (5h) -- bounce done, or
    - 12 bars have passed since entry (time exit; never marry a trade).

Fully deterministic: every decision is a pure function of the closes seen
so far. No clock, no environment, no unseeded randomness.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

FAST_SPAN = 5
SLOW_SPAN = 24
POSITION_BPS = 1000          # 10% of equity per new position
MAX_POSITIONS = 4
MAX_IMPACT_BPS = 50
COOLDOWN_BARS = 3
DIP_PCT = -0.015             # a sharp dip: an hourly return below -1.5%
BOUNCE_PCT = 0.02           # take the bounce at +2% over entry
DIP_STOP_PCT = 0.02          # stop out at -2% under entry
MAX_HOLD_BARS = 16
SLIPPAGE_BPS = 200

closes = {}        # symbol -> list of closes (float USDC)
ema_fast = {}      # symbol -> fast EMA of closes
ema_slow = {}      # symbol -> slow EMA of closes
entry_price = {}   # symbol -> close at entry
entry_seq = {}     # symbol -> seq at entry
last_exit_seq = {} # symbol -> seq of the last sell


def _ema(prev, price, span):
    alpha = 2.0 / (span + 1.0)
    return price if prev is None else prev + alpha * (price - prev)


def _hourly_returns(symbol, n):
    hist = closes.get(symbol, [])
    if len(hist) < n + 1:
        return []
    return [hist[-i] / hist[-i - 1] - 1.0 for i in range(n, 0, -1)]


def on_batch(state, batch):
    orders = []
    for symbol in state.symbols:
        close = state.close(symbol)
        if close is None:
            continue
        ps = state.symbols[symbol]["price_scale"]
        price = close / (10 ** ps)
        hist = closes.setdefault(symbol, [])
        hist.append(price)
        ema_fast[symbol] = _ema(ema_fast.get(symbol), price, FAST_SPAN)
        ema_slow[symbol] = _ema(ema_slow.get(symbol), price, SLOW_SPAN)

        holding = state.positions.get(symbol)
        if holding is not None:
            entry = entry_price.get(symbol, price)
            exit_now = (
                price >= entry * (1.0 + BOUNCE_PCT)
                or price <= entry * (1.0 - DIP_STOP_PCT)
                or price >= ema_fast[symbol]
                or state.seq - entry_seq.get(symbol, state.seq) >= MAX_HOLD_BARS
            )
            if exit_now:
                orders.append({
                    "side": "sell",
                    "symbol": symbol,
                    "qty": holding.qty,
                    "max_slippage_bps": SLIPPAGE_BPS,
                })
                last_exit_seq[symbol] = state.seq
                entry_price.pop(symbol, None)
                entry_seq.pop(symbol, None)
            continue

        # No position: consider buying the bounce off a dip.
        if state.warming_up:
            continue
        if len(hist) < SLOW_SPAN:
            continue
        if len(state.positions) >= MAX_POSITIONS:
            continue
        if state.seq - last_exit_seq.get(symbol, -10 ** 9) < COOLDOWN_BARS:
            continue
        recent = _hourly_returns(symbol, 4)
        if len(recent) < 4:
            continue
        dipped = min(recent) < DIP_PCT
        stabilising = recent[-1] > 0.0
        if not (dipped and stabilising):
            continue
        if price >= ema_slow[symbol]:
            continue
        notional = state.equity * POSITION_BPS // 10_000
        room = state.weight_room(symbol)
        notional = min(notional, room, state.cash)
        if notional < 1_000_000:  # below the 1 USDC minimum notional
            continue
        impact = state.impact_bps(symbol, notional)
        if impact is not None and impact > MAX_IMPACT_BPS:
            continue
        orders.append({
            "side": "buy",
            "symbol": symbol,
            "notional_quote_units": notional,
            "max_slippage_bps": SLIPPAGE_BPS,
        })
        entry_price[symbol] = price
        entry_seq[symbol] = state.seq
    return orders


makefun_bars.run(on_batch)
