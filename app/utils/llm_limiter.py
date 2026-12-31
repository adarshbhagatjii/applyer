"""Shared request and token limiter for Groq LLM calls."""

import asyncio
import re
import time
from collections import deque
from typing import Mapping

from app.config import settings


def estimate_tokens(text: str) -> int:
    """Conservative text token estimate: roughly four characters per token."""
    return max(1, len(text or "") // 4)


def parse_reset_seconds(value: str | None) -> float:
    if not value:
        return 0.0

    match = re.fullmatch(r"(?:(\d+)m)?([\d.]+)s", value.strip())
    if match:
        minutes = float(match.group(1) or 0)
        seconds = float(match.group(2))
        return minutes * 60 + seconds
    return float(value) if value.replace(".", "", 1).isdigit() else 0.0


class GroqRateLimiter:
    """One process-wide limiter shared by every agent."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._minute_requests: deque[float] = deque()
        self._minute_input: deque[tuple[float, int]] = deque()
        self._minute_output: deque[tuple[float, int]] = deque()
        self._day_requests: deque[float] = deque()
        self._day_tokens: deque[tuple[float, int]] = deque()
        self._remaining_requests = settings.groq_rpd
        self._remaining_tokens = settings.groq_tpm
        self._retry_wait = 0.0
        self.calls = 0
        self.retries = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.elapsed_seconds = 0.0

    def begin_call(self) -> float:
        self.calls += 1
        return time.perf_counter()

    def finish_call(self, started_at: float, input_tokens: int, output_tokens: int) -> None:
        self.elapsed_seconds += time.perf_counter() - started_at
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens

    def mark_retry(self) -> None:
        self.retries += 1

    def snapshot(self) -> dict[str, int | float]:
        return {
            "calls": self.calls,
            "retries": self.retries,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.input_tokens + self.output_tokens,
            "elapsed_seconds": round(self.elapsed_seconds, 3),
        }

    def update_from_headers(
        self,
        headers: Mapping[str, str] | None,
        *,
        include_retry_after: bool = True,
    ) -> None:
        if not headers:
            return

        normalized = {str(key).lower(): str(value) for key, value in headers.items()}
        if include_retry_after and "retry-after" in normalized:
            self._retry_wait = max(
                self._retry_wait,
                parse_reset_seconds(normalized["retry-after"]),
            )

        limit_requests = normalized.get("x-ratelimit-limit-requests")
        remaining_requests = normalized.get("x-ratelimit-remaining-requests")
        limit_tokens = normalized.get("x-ratelimit-limit-tokens")
        remaining_tokens = normalized.get("x-ratelimit-remaining-tokens")

        if remaining_requests and remaining_requests.isdigit():
            self._remaining_requests = int(remaining_requests)
        if remaining_tokens and remaining_tokens.isdigit():
            self._remaining_tokens = int(remaining_tokens)

        reset_tokens = normalized.get("x-ratelimit-reset-tokens")
        if include_retry_after and reset_tokens:
            self._retry_wait = max(self._retry_wait, parse_reset_seconds(reset_tokens))

    async def wait(self, estimated_input: int, estimated_output: int) -> None:
        while True:
            async with self._lock:
                now = time.monotonic()
                minute_cutoff = now - 60
                day_cutoff = now - 86400

                while self._minute_requests and self._minute_requests[0] < minute_cutoff:
                    self._minute_requests.popleft()
                while self._minute_input and self._minute_input[0][0] < minute_cutoff:
                    self._minute_input.popleft()
                while self._minute_output and self._minute_output[0][0] < minute_cutoff:
                    self._minute_output.popleft()
                while self._day_requests and self._day_requests[0] < day_cutoff:
                    self._day_requests.popleft()
                while self._day_tokens and self._day_tokens[0][0] < day_cutoff:
                    self._day_tokens.popleft()

                minute_input = sum(value for _, value in self._minute_input)
                minute_output = sum(value for _, value in self._minute_output)
                day_tokens = sum(value for _, value in self._day_tokens)

                rpm_wait = 60 if len(self._minute_requests) >= settings.groq_rpm else 0
                tpm_wait = 60 if minute_input + minute_output + estimated_input + estimated_output >= settings.groq_tpm else 0
                rpd_wait = 86400 if len(self._day_requests) >= settings.groq_rpd else 0
                tpd_wait = 86400 if day_tokens + estimated_input + estimated_output >= settings.groq_tpd else 0
                wait = max(rpm_wait, tpm_wait, rpd_wait, tpd_wait, self._retry_wait)
                self._retry_wait = 0.0

                if wait <= 0:
                    self._minute_requests.append(now)
                    self._day_requests.append(now)
                    return

            await asyncio.sleep(min(wait + 0.25, 60))

    async def record_usage(self, input_tokens: int, output_tokens: int) -> None:
        now = time.monotonic()
        async with self._lock:
            self._minute_input.append((now, max(0, input_tokens)))
            self._minute_output.append((now, max(0, output_tokens)))
            self._day_tokens.append((now, max(0, input_tokens + output_tokens)))


groq_limiter = GroqRateLimiter()
