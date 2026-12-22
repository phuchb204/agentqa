from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

from agentqa.contracts.models import Usage

OPENCODE_ROUTES = {"opencode_go", "opencode_go_decision", "opencode_zen"}
GO_RATES_20261222 = {
    "beam-contributor": ("0", "0", "0"),
    "claude-haiku-5-5": ("0.1", "0.5", "0.01"),
    "deepseek-v4-pro": ("0.66", "1.98", "0.022"),
    "deepseek-v4.1-flash": ("0.15", "0.6", "0.003"),
    "deepseek-v4.1-flash-fast": ("0.3", "1.2", "0.006"),
    "gemini-4-argon": ("4", "20", "0.2"),
    "gemini-decision-1": ("0.1", "0", "0.1"),
    "gemini-decision-2": ("0.1", "0", "0.1"),
    "gemini-embedding-2": ("0.2", "0", "0.2"),
    "glm-5.3": ("1.4", "4.4", "0.26"),
    "glm-5.3-fast": ("2.8", "8.8", "0.52"),
    "glm-5.3-flash": ("0.15", "0.5", "0.03"),
    "glm-5.4": ("1.4", "4.4", "0.26"),
    "gpt-5.6-luna": ("0.2", "1.2", "0.02"),
    "gpt-6-luna": ("0.1", "0.5", "0.01"),
    "gpt-6-luna-decision": ("0.1", "0", "0.01"),
    "grok-4.7": ("2", "6", "0.5"),
    "hy4": ("0.834", "2.501", "0.042"),
    "hy4-flash": ("0.07", "0.281", "0.003"),
    "iceman-contributor-free": ("0", "0", "0"),
    "jev-1.14": ("0.042", "0", "0.042"),
    "jev-1.16": ("0.021", "0", "0.021"),
    "kimi-k3": ("3", "15", "0.3"),
    "kimi-k3.1-pro": ("2", "10", "0.2"),
    "kimi-k3.1-pro-fast": ("4", "20", "0.4"),
    "longcat-2.5": ("0.3", "1.2", "0.006"),
    "mimo-v2.6-flash": ("0.14", "0.28", "0.0028"),
    "mimo-v2.6-pro": ("0.435", "0.87", "0.003625"),
    "minimax-m3": ("0.3", "1.2", "0.06"),
    "minimax-m3.1-flash": ("0.15", "0.6", "0.015"),
    "minimax-m4": ("0.8", "3.1", "0.05"),
    "muse-ember-1.1": ("0.07", "0.35", "0.002"),
    "qwen3-embedding-8b": ("0.01", "0", "0.01"),
    "qwen3.7-plus": ("0.4", "1.6", "0.04"),
    "qwen3.8-flash": ("0.15", "0.47", "0.016"),
    "qwen3.8-max": ("2", "6", "0.25"),
    "qwen4-max": ("1.5", "4.5", "0.075"),
    "step-5": ("1", "2.7", "0.1"),
    "subq-savant-1.4-free": ("0", "0", "0"),
    "text-embedding-3-small": ("0.02", "0", "0.02"),
}
LONG_CONTEXT = {
    "claude-haiku-5-5": (100000, ("0.5", "2.5", "0.05")),
    "gpt-5.6-luna": (272000, ("0.4", "1.8", "0.04")),
    "gpt-6-luna": (272000, ("0.2", "0.75", "0.02")),
    "gpt-6-luna-decision": (272000, ("0.2", "0", "0.02")),
    "grok-4.7": (200000, ("4", "12", "1")),
    "minimax-m3": (512000, ("0.6", "2.4", "0.12")),
    "qwen3.7-plus": (256000, ("1.2", "4.8", "0.12")),
}
PEAK_MODELS = {"deepseek-v4-pro", "deepseek-v4.1-flash-fast", "deepseek-v4.1-flash"}


def token_cost(
    usage: Usage, input_rate: Decimal, output_rate: Decimal, cache_rate: Decimal | None = None
) -> Decimal | None:
    if usage.input_tokens is None or (usage.output_tokens is None and output_rate != 0):
        return None
    cached = usage.cached_tokens or 0
    if not 0 <= cached <= usage.input_tokens or (usage.output_tokens or 0) < 0:
        return None
    read_rate = input_rate if cache_rate is None else cache_rate
    return (
        (usage.input_tokens - cached) * input_rate + cached * read_rate + (usage.output_tokens or 0) * output_rate
    ) / 1_000_000


def go_list_cost(model: str, usage: Usage, at: datetime) -> Decimal | None:
    utc = at.astimezone(UTC)
    rates = GO_RATES_20261222.get(model)
    if rates is None or utc.date() < date(2026, 12, 22):
        return None
    if model == "jev-1.16" and utc.date() > date(2026, 12, 31):
        rates = ("0.042", "0", "0.042")
    if model in LONG_CONTEXT:
        threshold, long_rates = LONG_CONTEXT[model]
        if (usage.input_tokens or 0) > threshold:
            rates = long_rates
    amount = token_cost(usage, *map(Decimal, rates))
    if amount is not None and model in PEAK_MODELS and utc.weekday() < 5 and (1 <= utc.hour < 4 or 6 <= utc.hour < 10):
        return amount * 2
    return amount
