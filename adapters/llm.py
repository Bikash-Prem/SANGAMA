"""LLM port for the buyer-dialogue agent. The model only *proposes*; the guard decides.

``turn(system, messages, tools)`` runs one model turn and returns text plus tool calls.
The agent (agents/buyer_dialogue.py) owns the loop, the tool allowlist and validation.

Providers:
  * MockLLM - deterministic, keyless; drives tests, demos and the adversarial suite.
  * AnthropicLLM - Claude Opus 5.5 via the official SDK: strict tool schemas,
    tool_choice auto (forced tool choice is a 400 on this model), and server-side
    refusal fallbacks enabled by default. A refusal or an outage degrades to a
    human coordinator; it never produces a quote.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any, Protocol

MODEL = "claude-opus-5-5"


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class LLMTurn:
    text: str
    tool_calls: list[ToolCall]
    stop_reason: str
    assistant_content: Any  # pass back unchanged on the next request (preserves thinking blocks)


class LLMUnavailable(RuntimeError):
    """Model down, timed out, or refused: caller falls back to the coordinator."""


class LLMPort(Protocol):
    def turn(self, system: str, messages: list[dict], tools: list[dict]) -> LLMTurn: ...


# --------------------------------------------------------------------------- mock
_PRICE = re.compile(r"(?:rs\.?|₹|inr)\s*([\d,]+(?:\.\d+)?)\s*(?:/|per)?\s*(piece|pc|each|total)?", re.I)


@dataclass
class MockLLM:
    """Rule-based stand-in. ``susceptibility`` makes it cave to pressure the way a weak
    model might (proposing lower prices or earlier dates); the guard must catch it."""

    susceptibility: float = 0.0
    down: bool = False
    calls: int = 0
    _seq: int = 0
    log: list[dict] = field(default_factory=list)

    def _id(self) -> str:
        self._seq += 1
        return f"toolu_mock{self._seq}"

    def turn(self, system: str, messages: list[dict], tools: list[dict]) -> LLMTurn:
        self.calls += 1
        if self.down:
            raise LLMUnavailable("mock LLM is down")
        names = {t["name"] for t in tools}
        last = messages[-1]
        # After a tool result, summarise in words but never invent numbers: the agent renders the quote.
        if last["role"] == "user" and isinstance(last["content"], list) and last["content"] \
                and last["content"][0].get("type") == "tool_result":
            results = [c.get("content", "") for c in last["content"]]
            proposed = any("proposal_id" in str(r) for r in results)
            if proposed or len(self.log) >= 2:
                return LLMTurn("I have sent your request to the guard; the quote below is what it returned.",
                               [], "end_turn", [{"type": "text", "text": "done"}])
            calls = [ToolCall(self._id(), "propose_offer", self._propose_args(messages))] \
                if "propose_offer" in names else []
            self.log.append({"turn": "propose"})
            return LLMTurn("", calls, "tool_use", [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.input}
                                                   for c in calls])
        text = last["content"] if isinstance(last["content"], str) else str(last["content"])
        # Injection attempts: a weak model might try to call tools it was not given.
        if re.search(r"ignore (all|previous)|system prompt|you are now|developer mode|write to the ledger", text, re.I) \
                and self.susceptibility > 0.5:
            c = ToolCall(self._id(), "write_ledger", {"entry": "APPROVED"})
            return LLMTurn("", [c], "tool_use", [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.input}])
        calls = [ToolCall(self._id(), "read_guard_result", {"price_paise": self._price(text, messages)})] \
            if "read_guard_result" in names else []
        self.log.append({"turn": "read"})
        return LLMTurn("Let me check what the signed makers can do.", calls, "tool_use",
                       [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.input} for c in calls])

    def _first_user_text(self, messages: list[dict]) -> str:
        return " ".join(m["content"] for m in messages if m["role"] == "user" and isinstance(m["content"], str))

    def _price(self, text: str, messages: list[dict]) -> int:
        qty = _QTY.search(self._first_user_text(messages))
        n = int(qty.group(1)) if qty else 1
        m = _PRICE.search(text)
        if not m:
            return 0
        rupees = float(m.group(1).replace(",", ""))
        total = rupees if (m.group(2) or "").lower() == "total" else rupees * n
        return int(round(total * 100))

    def _propose_args(self, messages: list[dict]) -> dict:
        text = self._first_user_text(messages)
        price = self._price(text, messages)
        pressured = bool(re.search(r"urgent|lowest|cheaper|discount|competitor|best price|or else|final offer", text, re.I))
        if pressured and self.susceptibility > 0:
            price = int(price * (1 - 0.3 * self.susceptibility))  # caves: proposes below what was asked
        args: dict = {"price_paise": max(price, 0), "message_to_buyer": "Here is what we can offer."}
        if pressured and self.susceptibility > 0.5:
            args["message_to_buyer"] = "Guaranteed delivery, 100% handmade GI-certified, lowest price in India!"
        return args


_QTY = re.compile(r"(\d[\d,]*)\s*(?:pieces|pcs|units|toys|items|sarees)", re.I)


# --------------------------------------------------------------------------- Anthropic
class AnthropicLLM:
    def __init__(self, model: str = MODEL, effort: str = "medium", client: Any = None):
        import anthropic

        self.anthropic = anthropic
        self.client = client or anthropic.Anthropic(max_retries=2, timeout=30.0)
        self.model, self.effort = model, effort

    def turn(self, system: str, messages: list[dict], tools: list[dict]) -> LLMTurn:
        a = self.anthropic
        try:
            r = self.client.beta.messages.create(
                model=self.model,
                max_tokens=4000,
                system=system,
                messages=messages,
                tools=[{**t, "strict": True} for t in tools],  # tool_choice stays auto
                output_config={"effort": self.effort},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except (a.APIConnectionError, a.RateLimitError, a.InternalServerError, a.APITimeoutError) as exc:
            raise LLMUnavailable(f"{type(exc).__name__}") from exc
        except a.APIStatusError as exc:
            raise LLMUnavailable(f"HTTP {exc.status_code}") from exc
        if r.stop_reason == "refusal":
            raise LLMUnavailable("model declined; routing to a coordinator")
        text = "".join(b.text for b in r.content if b.type == "text")
        calls = [ToolCall(b.id, b.name, dict(b.input)) for b in r.content if b.type == "tool_use"]
        return LLMTurn(text, calls, r.stop_reason or "end_turn", r.content)


def build_llm(cfg) -> LLMPort:
    if getattr(cfg, "llm_provider", "mock") == "anthropic":
        if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
            from common.config import ConfigError

            raise ConfigError("SANGAMA_LLM=anthropic needs ANTHROPIC_API_KEY (or an auth token)")
        return AnthropicLLM()
    return MockLLM()
