"""One place for every Claude call: structured output, refusal handling and cost logging."""
from decimal import Decimal

import anthropic
from django.conf import settings
from pydantic import BaseModel

from stories.models import CostLog

MODEL = "claude-opus-5-5"
PRICE_PER_MTOK = (Decimal("4"), Decimal("20"))  # USD (input, output) for MODEL


class AIError(Exception):
    pass


def default_client():
    return anthropic.Anthropic()


def call_structured(output_model: type[BaseModel], system: str, prompt: str, *, purpose: str,
                    episode=None, client=None, effort: str = "high"):
    """Ask Claude for `output_model` and log the cost.

    Returns (parsed_output, cost_log). Raises AIError on refusal or truncation (the cost is
    still logged, because the tokens were still billed).
    """
    client = client or default_client()
    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": effort},
        output_format=output_model,
        # On a safety decline the API retries on a fallback model inside the same call.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    cost = log_cost(response.usage, purpose=purpose, episode=episode)
    if response.stop_reason == "refusal":
        raise AIError(f"{purpose}: model declined the request")
    if response.stop_reason == "max_tokens" or response.parsed_output is None:
        raise AIError(f"{purpose}: incomplete response (stop_reason={response.stop_reason})")
    return response.parsed_output, cost


def log_cost(usage, *, purpose: str, episode=None) -> CostLog:
    in_price, out_price = PRICE_PER_MTOK
    usd = (Decimal(usage.input_tokens) * in_price + Decimal(usage.output_tokens) * out_price) / Decimal(1_000_000)
    thb = (usd * Decimal(str(settings.USD_TO_THB))).quantize(Decimal("0.01"))
    return CostLog.objects.create(
        episode=episode, provider=f"claude:{purpose}", amount_thb=thb,
        note=f"{usage.input_tokens} in / {usage.output_tokens} out tokens",
    )
