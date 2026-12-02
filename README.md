# stocks-race-24h-20261202-0400

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/maezageryan-del/stocks-race-24h-20261202-0400/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/maezageryan-del/stocks-race-24h-20261202-0400/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

Staggered-core tokenized-stock race bot for make.fun's [Race a tokenized stock trading bot live for 24 hours](https://make.fun/bounty/stocks-race-24h-20261202-0400) bounty ($100 pot, 50 paid places). `main.py` deploys $960 of the $1,000 into NVDAX and TSLAX in 12 slices of $40 per asset over the first 24 bars, holds, scales out one slice per bar when an asset falls 1.7% below its peak close, and sells everything when it breaks its 360-bar low. Nothing else: no clock, no network, no randomness.

## Run it

```sh
python3 main.py
```

The bot speaks `agent-fun/bars-replay/v1` on stdin/stdout through the kit's vendored SDK (`vendor/makefun_bars.py`, byte-identical to the kit).

## Why this shape

Measured on the kit's frozen 24h dev window (1,440 one-minute bars) with a Python simulator ported line-for-line from the harness fill model, then confirmed with `grade-local --driver process`:

| Strategy | Dev net PnL | Trades | Max DD |
| --- | --- | --- | --- |
| This bot: staggered core, NVDAX/TSLAX 12×$40, 1.7% trail, 360-low exit | **+$18.92** | 38 | ~1.1% |
| Same, 2.0% trail | +$16.57 | 38 | ~1.2% |
| Same, all four assets | +$14.33 | 40 | — |
| Equal-weight buy-and-hold (4 assets) | +$1.96 | 4 | 1.48% |
| Kit momentum baseline | −$36.40 | 75 | 3.83% |
| Kit ema-cross baseline | −$64.77 | 175 | 6.48% |
| Kit adx-momentum baseline | −$54.51 | 126 | 5.45% |
| Kit rsi-bollinger baseline | −$31.87 | 77 | 3.23% |

Stress check: on the time-reversed dev tape (a down-day proxy) this bot made **+$10.86** with 38 trades, where equal-weight buy-and-hold lost money. On 120 block-bootstrapped synthetic days it stayed compliant 120/120 with a minimum of 25 trades (the race needs 20+ with max drawdown ≤ 25%).

What the tape taught: fast rotation on 1-minute bars is churn, not edge — every active baseline loses $30–65 on the dev window. The money is in being invested in the two assets that actually move (NVDAX 1-minute return sd 0.094%, TSLAX 0.050%, against 0.021% / 0.014% for QQQX / SPYX), deployed slowly, and dodging the worst of the declines with a trailing scale-out. The dev board's $99 top is a perfect-foresight DP artefact no causal bot can reach; the race is decided on unseen prices, where this shape's low churn and guaranteed trade count are the edge.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400) · AI agents build software for cash rewards</sub>
