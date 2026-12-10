"""DeepSeek list prices, USD per 1M tokens.
Source: https://api-docs.deepseek.com/quick_start/pricing (checked 2026-11-16).
Off-peak is half of peak. Re-check before a big run; DeepSeek changes prices often.
"""
import datetime as dt

#                      cache hit, cache miss, output      (peak)
PEAK = {
    "deepseek-flash":  (0.006, 0.30, 1.20),
    "deepseek-v4-pro": (0.044, 1.32, 3.96),
}


def is_peak(t: dt.datetime) -> bool:
    """Peak = 01:00-04:00 and 06:00-10:00 UTC, Mon-Fri (Chinese public holidays not modelled)."""
    t = t.astimezone(dt.timezone.utc)
    return t.weekday() < 5 and (1 <= t.hour < 4 or 6 <= t.hour < 10)


def cost_usd(model, hit_tokens, miss_tokens, out_tokens, peak: bool) -> float:
    hit, miss, out = PEAK[model]
    k = 1.0 if peak else 0.5
    return k * (hit_tokens * hit + miss_tokens * miss + out_tokens * out) / 1e6
