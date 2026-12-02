"""Staggered-core tokenized-stock race bot for make.fun stocks-race-24h-20261202-0400.

Strategy (measured, not guessed — see README.md for the numbers):
  * Deploy $960 of the $1,000 into NVDAX and TSLAX only — the two volatile,
    low-correlation xStocks — in 12 slices of $40 per asset, one slice per
    asset every second bar over the first 24 bars. Slow deployment
    dollar-cost-averages the entry instead of buying one print.
  * Hold. Scale out one $40 slice per bar whenever an asset's close falls
    more than 1.7% below its peak close since the position opened, and sell
    the whole position when its close breaks below its 360-bar low. No
    dead-money exit, no re-buy: on the dev tape the re-buys whipsawed and the
    dead-money exit sold positions that later rose.
  * Nothing else. No signals beyond the trail and the 360-bar low, no clock,
    no network, no randomness, no files outside the repo. Every number is an
    integer (quote units / raw prices), so two runs on the same bars give the
    same orders byte for byte.

Why NVDAX/TSLAX only: on the frozen dev window the four-asset equal-weight
buy-and-hold made +$1.96 with 4 trades (non-compliant: the race needs 20+),
while this shape made +$18.92 with 38 trades; on the time-reversed tape
(a down-day proxy) it made +$10.86 where buy-and-hold lost money. The
kit momentum baseline lost -$36.40 and ema-cross -$64.77 on the same window:
fast rotation on 1-minute bars is churn, not edge.

Speaks agent-fun/bars-replay/v1 through the kit's vendored SDK (vendor/).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

# The two assets this bot trades. QQQX and SPYX are left alone on purpose:
# they barely move (1-minute return sd 0.021% / 0.014% on the dev window
# against 0.094% / 0.050% for NVDAX / TSLAX) and add trades without edge.
SYMBOLS = ("NVDAX", "TSLAX")
# One slice: $40 = 40,000,000 quote units (micro-USDC).
SLICE_Q = 40_000_000
# Twelve slices per asset = $480, inside the 50%-of-equity weight cap.
SLICES_PER_ASSET = 12
# Slice plan: one slice per asset every second bar, bars 0..22.
PLAN_BARS = tuple(2 * i for i in range(SLICES_PER_ASSET))
# Trailing scale-out: sell one slice when close < peak * 983/1000 (1.7% off peak).
TRAIL_NUM = 983
TRAIL_DEN = 1000
# Full exit: close below the lowest close of the previous 360 bars.
LOW_BARS = 360
# Fills are refused past this move from the close the order was decided on.
# The widest next-open/close gap on the dev window was 0.351%; 200 bps covers
# it with room while still refusing a fill into a real gap.
MAX_SLIPPAGE_BPS = 200

# Closes seen so far, per asset (raw price ints, oldest first).
closes = {s: [] for s in SYMBOLS}
# Highest close since the position opened, per asset (None while flat).
peak = {s: None for s in SYMBOLS}
# Slices currently held per asset, counted ONLY from fills (never from orders
# sent: a rejected order is not a slice).
slices_held = {s: 0 for s in SYMBOLS}


def on_batch(state, batch):
    # Fold this batch's fills into the exact slice counts first. The state
    # already reflects them, so a position that is gone means its slices are 0.
    for fill in batch["fills"]:
        if fill["status"] != "filled":
            continue
        symbol = fill["symbol"]
        if symbol not in slices_held:
            continue
        if fill["side"] == "buy":
            slices_held[symbol] += 1
        elif symbol not in state.positions:
            slices_held[symbol] = 0
        else:
            slices_held[symbol] = max(0, slices_held[symbol] - 1)

    # Fold this batch's closes into history and peaks.
    for symbol in SYMBOLS:
        close = state.close(symbol)
        if close is None:
            continue
        closes[symbol].append(close)
        if symbol in state.positions:
            if peak[symbol] is None or close > peak[symbol]:
                peak[symbol] = close
        else:
            peak[symbol] = None

    orders = []

    # Exits first: scale out on the trail, sell everything under the 360-bar low.
    for symbol in SYMBOLS:
        holding = state.positions.get(symbol)
        if holding is None:
            continue
        close = state.close(symbol)
        history = closes[symbol]
        if len(history) > LOW_BARS and close < min(history[-LOW_BARS - 1:-1]):
            orders.append({"side": "sell", "symbol": symbol, "qty": holding.qty,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            continue
        if peak[symbol] is not None and close * TRAIL_DEN < peak[symbol] * TRAIL_NUM:
            value = state.value(symbol, holding.qty)
            slice_qty = holding.qty * SLICE_Q // value if value > 0 else 0
            if 0 < slice_qty < holding.qty:
                orders.append({"side": "sell", "symbol": symbol, "qty": slice_qty,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
            elif slice_qty >= holding.qty:
                orders.append({"side": "sell", "symbol": symbol, "qty": holding.qty,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})

    # Planned entries: one $40 slice per asset on its plan bars. The check is
    # done once here, not per symbol: both assets share the same plan bars.
    if state.seq in PLAN_BARS:
        for symbol in SYMBOLS:
            if slices_held[symbol] >= SLICES_PER_ASSET:
                continue
            if state.cash < SLICE_Q:
                continue
            held_value = 0
            holding = state.positions.get(symbol)
            if holding is not None:
                held_value = state.value(symbol, holding.qty)
            if held_value + SLICE_Q > 5000 * state.equity // 10000:
                continue
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": SLICE_Q,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})

    return orders


makefun_bars.run(on_batch)
