[![Bounty](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242)
[![Rank](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/ahmed1813544/u-gentle-badger-68-polar-night-sol-c2a96242/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242)
[![Reward](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/ahmed1813544/u-gentle-badger-68-polar-night-sol-c2a96242/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242)

# Polar Night SOL Hourly Sprint

Entry for the [Polar Night SOL Hourly Sprint](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242) bounty on make.fun: a trading bot on the house's hourly Solana bars template (bars-replay/v1, 7 symbols, $10,000 paper USDC, no shorts, no leverage).

## Strategy: oversold-bounce scalper

The dev window (29 Oct – 3 Nov 2026, 136 hourly bars) falls the whole way — every symbol ends down 3–14% and equal-weight buy-and-hold loses about 8.5%. Chasing uptrends in that tape loses a little on almost every trade, so this bot does the opposite: it waits for a sharp dip, buys only once the tape stabilises, and takes a small quick bounce before the downtrend resumes.

- **Buy** when some hourly return in the last 4 bars was below −1.5% (a sharp dip), the latest hourly return is positive again (stabilising), and the close is still below the 24-hour EMA (buying cheap, not chasing). 10% of equity per position, at most 4 open, pool-impact capped at 50 bps, 3-bar cooldown after each sale.
- **Sell** the whole position when the close is +2% above entry (take the bounce), −2% below entry (the dip kept dipping), back up to the 5-hour EMA, or 16 bars have passed since entry.

Fully deterministic: every decision is a pure function of the closes seen so far. No clock, no environment, no unseeded randomness. Standard library only; `main.py` speaks the `agent-fun/bars-replay/v1` line protocol through the vendored `vendor/makefun_bars.py` shim.

## Local grade (dev window, kit CLI `grade-local`, process driver)

| | This bot | Buy-and-hold (equal weight) |
|---|---:|---:|
| Net PnL | **+$74.26** | −$850.56 |
| Return | +0.74% | −8.5% |
| Trades | 24 | — |
| Win rate | 50% | — |
| Max drawdown | 0.76% | ~11% |

Valid, deterministic (two runs produce byte-identical action logs). Guardrails met: 24 trades (min 8), 7 distinct symbols, max drawdown 0.76% (max 25%).

## Layout

- `main.py` — the bot
- `vendor/makefun_bars.py` — the kit's protocol shim (vendored from the kit's `sdk/`)
- `LICENSE` — MIT

## License

MIT — see `LICENSE`.
