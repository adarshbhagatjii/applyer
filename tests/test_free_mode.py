import asyncio
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from app.agents import extractor as extractor_module
from app.agents import free_mode as free_mode_module
from app.agents.free_mode import FREE_MODE_PROMPT, free_mode_agent
from app.api import routes_apply
from app.config import settings
from app.graph import builder as graph_builder
from app.graph.nodes import free_mode_node as free_node_module
from app.graph.nodes.free_mode_node import free_mode_node
from app.graph.state import create_initial_state
from app.schemas.email import MatchingResult
from app.schemas.free_mode import FreeModeOutput
from app.schemas.job_info import JobInfo
from app.schemas.profile import UserProfile
from app.utils import structured_output
from app.utils.free_mode_cache import FreeModeCache
from app.utils.llm_usage import start_llm_usage_tracking, stop_llm_usage_tracking


class TinyResult(BaseModel):
    value: str


class FakeLLMResponse:
    content = '{"value":"ok"}'
    usage_metadata = {"input_tokens": 12, "output_tokens": 8}
    response_metadata = {"headers": {}}


class FakeLLM:
    def __init__(self, outcomes=None):
        self.outcomes = list(outcomes or [FakeLLMResponse()])
        self.attempts = 0
        self.bound = None

    def bind(self, **kwargs):
        self.bound = kwargs
        return self

    async def ainvoke(self, _messages):
        self.attempts += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def _disable_rate_waits(monkeypatch):
    monkeypatch.setattr(structured_output.groq_limiter, "wait", AsyncMock())
    monkeypatch.setattr(structured_output.groq_limiter, "record_usage", AsyncMock())


@pytest.mark.parametrize(
    ("low_usage", "expected_reasoning_effort"),
    [(False, None), (True, "low")],
)
@pytest.mark.asyncio
async def test_structured_call_uses_selected_effort_and_tracks_usage(
    monkeypatch,
    low_usage,
    expected_reasoning_effort,
):
    _disable_rate_waits(monkeypatch)
    llm = FakeLLM()
    llm_options = {}
    monkeypatch.setattr(
        structured_output,
        "get_llm",
        lambda **kwargs: llm_options.update(kwargs) or llm,
    )
    usage, token = start_llm_usage_tracking()
    try:
        result = await structured_output.invoke_structured_messages(
            [HumanMessage(content="short prompt")],
            TinyResult,
            temperature=0,
            max_tokens=128,
            agent_name="Test",
            low_usage=low_usage,
        )
    finally:
        stop_llm_usage_tracking(token)

    assert result.value == "ok"
    assert llm_options["reasoning_effort"] == expected_reasoning_effort
    assert usage.calls == 1
    assert usage.total_tokens == 20


@pytest.mark.asyncio
async def test_free_agent_makes_one_combined_low_effort_call(monkeypatch):
    output = FreeModeOutput(
        recommendation="do_not_apply",
        company="Acme",
        job_title="Engineer",
        matching=MatchingResult(recommendation="poor_fit", match_score=1),
        email_subject=None,
        email_body=None,
    )
    invoke = AsyncMock(return_value=output)
    monkeypatch.setattr(free_mode_module, "invoke_structured_prompt", invoke)

    result = await free_mode_agent.match_and_draft(_valid_profile(), _valid_job())

    assert result is output
    invoke.assert_awaited_once()
    assert invoke.await_args.kwargs["low_usage"] is True
    assert invoke.await_args.args[2] is FreeModeOutput


@pytest.mark.asyncio
async def test_standard_extractor_keeps_default_mode_request(monkeypatch):
    monkeypatch.setattr(settings, "free_llm", False)
    job = JobInfo(
        company="Legacy Corp",
        job_title="Software Engineer",
        job_description="Build software systems.",
        hr_emails=["jobs@legacy.example"],
    )
    invoke = AsyncMock(return_value=job)
    monkeypatch.setattr(extractor_module, "invoke_structured_prompt", invoke)

    result = await extractor_module.extractor_agent.extract_from_text(
        "Unique legacy extraction request with enough descriptive text."
    )

    assert result.success is True
    invoke.assert_awaited_once()
    assert invoke.await_args.kwargs["low_usage"] is False
    assert invoke.await_args.kwargs["max_tokens"] == 4096


class FakeGroqError(Exception):
    status_code = 429

    def __init__(self, message, retry_after):
        super().__init__(message)
        self.body = {"error": {"message": message}}
        self.response = SimpleNamespace(
            status_code=429,
            headers={"retry-after": retry_after},
            json=lambda: self.body,
        )


@pytest.mark.asyncio
async def test_free_mode_daily_429_is_not_retried_and_includes_wait(monkeypatch):
    _disable_rate_waits(monkeypatch)
    llm = FakeLLM(
        [FakeGroqError("Rate limit reached for tokens per day (TPD)", "7200")]
    )
    monkeypatch.setattr(structured_output, "get_llm", lambda **_kwargs: llm)
    sleep = AsyncMock()
    monkeypatch.setattr(structured_output.asyncio, "sleep", sleep)

    with pytest.raises(structured_output.LLMRateLimitError, match="7200 seconds"):
        await structured_output.invoke_structured_messages(
            [HumanMessage(content="short prompt")],
            TinyResult,
            temperature=0,
            max_tokens=128,
            agent_name="Test",
            low_usage=True,
        )

    assert llm.attempts == 1
    sleep.assert_not_awaited()


@pytest.mark.asyncio
async def test_free_mode_minute_429_waits_and_retries_once(monkeypatch):
    _disable_rate_waits(monkeypatch)
    llm = FakeLLM(
        [
            FakeGroqError("Rate limit reached for requests per minute (RPM)", "0.25"),
            FakeLLMResponse(),
        ]
    )
    monkeypatch.setattr(structured_output, "get_llm", lambda **_kwargs: llm)
    sleep = AsyncMock()
    monkeypatch.setattr(structured_output.asyncio, "sleep", sleep)

    result = await structured_output.invoke_structured_messages(
        [HumanMessage(content="short prompt")],
        TinyResult,
        temperature=0,
        max_tokens=128,
        agent_name="Test",
        low_usage=True,
    )

    assert result.value == "ok"
    assert llm.attempts == 2
    sleep.assert_awaited_once_with(0.25)


@pytest.mark.asyncio
async def test_free_mode_cache_persists_steps_and_final_response(tmp_path):
    path = tmp_path / "free-cache.sqlite3"
    first_process = FreeModeCache(path)
    claim = await first_process.claim("same-request", "thread-1")
    assert claim["claimed"] is True

    await first_process.save_step("same-request", "extracted_job", {"company": "Acme"})
    await first_process.save_step("same-request", "combined_result", {"body": "draft"})
    await first_process.complete(
        "same-request",
        {"thread_id": "thread-1", "status": "awaiting_approval"},
    )

    restarted_process = FreeModeCache(path)
    cache_hit = await restarted_process.claim("same-request", "thread-2")

    assert cache_hit["cache_hit"] is True
    assert cache_hit["response"]["thread_id"] == "thread-1"
    assert cache_hit["extracted_job"] == {"company": "Acme"}
    assert cache_hit["combined_result"] == {"body": "draft"}


@pytest.mark.asyncio
async def test_free_mode_cache_allows_only_one_concurrent_claim(tmp_path):
    cache = FreeModeCache(tmp_path / "single-flight.sqlite3")

    first, second = await asyncio.gather(
        cache.claim("same-request", "thread-1"),
        cache.claim("same-request", "thread-2"),
    )

    assert sum(entry["claimed"] for entry in (first, second)) == 1
    duplicate = first if first.get("duplicate") else second
    assert duplicate["duplicate"] is True


@pytest.mark.asyncio
async def test_api_deduplicates_running_requests_and_reuses_completed_result(
    monkeypatch,
    tmp_path,
):
    class PausedGraph:
        def __init__(self):
            self.started = asyncio.Event()
            self.resume = asyncio.Event()
            self.calls = 0
            self.thread_id = None

        async def ainvoke(self, _state, config):
            self.calls += 1
            self.thread_id = config["configurable"]["thread_id"]
            self.started.set()
            await self.resume.wait()
            return {
                "current_stage": "awaiting_approval",
                "extracted_job": _valid_job(),
                "warnings": ["Manual review required"],
                "needs_manual_review": True,
            }

    graph = PausedGraph()
    profile = _valid_profile()
    profile_model = SimpleNamespace(
        updated_at=datetime(2026, 1, 1),
        profile_data=profile.model_dump(mode="json"),
    )
    user = SimpleNamespace(id=77)
    monkeypatch.setattr(routes_apply.settings, "free_llm", True)
    monkeypatch.setattr(
        routes_apply,
        "free_mode_cache",
        FreeModeCache(tmp_path / "api-cache.sqlite3"),
    )
    monkeypatch.setattr(routes_apply, "get_application_graph", AsyncMock(return_value=graph))

    first_task = asyncio.create_task(
        routes_apply._start_workflow(
            create_initial_state(text="Software engineer job posting at Acme." * 2),
            profile_model,
            user,
        )
    )
    await graph.started.wait()

    duplicate = await routes_apply._start_workflow(
        create_initial_state(text="Software engineer job posting at Acme." * 2),
        profile_model,
        user,
    )
    assert duplicate.status == "running"
    assert duplicate.thread_id == graph.thread_id
    assert graph.calls == 1

    graph.resume.set()
    completed = await first_task
    cached = await routes_apply._start_workflow(
        create_initial_state(text="Software engineer job posting at Acme." * 2),
        profile_model,
        user,
    )

    assert completed.needs_manual_review is True
    assert cached.thread_id == completed.thread_id
    assert cached.needs_manual_review is True
    assert graph.calls == 1


@pytest.mark.asyncio
async def test_failed_free_request_resumes_saved_steps_after_wait(tmp_path):
    cache = FreeModeCache(tmp_path / "retry.sqlite3")
    await cache.claim("same-request", "thread-1")
    await cache.save_step("same-request", "extracted_job", {"company": "Acme"})
    await cache.fail("same-request", "minute limit", retry_after_seconds=0.01)
    await asyncio.sleep(0.02)

    retry = await cache.claim("same-request", "thread-2")

    assert retry["claimed"] is True
    assert retry["thread_id"] == "thread-2"
    assert retry["extracted_job"] == {"company": "Acme"}


def _valid_profile():
    return UserProfile(
        full_name="Alex Example",
        email="alex@example.com",
        summary="Software engineer experienced in building reliable software.",
        technical_skills=["Python"],
    )


def _valid_job():
    return JobInfo(
        company="Acme",
        job_title="Senior Engineer",
        job_description="Build and maintain software systems.",
        hr_emails=["jobs@acme.com"],
    )


def _long_factual_body():
    sentence = (
        "My profile describes experience building reliable software and "
        "working with Python on engineering projects."
    )
    return " ".join([sentence] * 20)


@pytest.mark.asyncio
async def test_free_mode_node_marks_valid_draft_for_manual_review(monkeypatch):
    response = FreeModeOutput(
        recommendation="apply",
        company="Acme",
        job_title="Senior Engineer",
        matching=MatchingResult(
            recommendation="apply",
            match_score=8.0,
            matched_skills=["Python"],
        ),
        email_subject="Application for Senior Engineer at Acme",
        email_body=_long_factual_body(),
    )
    agent = SimpleNamespace(match_and_draft=AsyncMock(return_value=response))
    monkeypatch.setattr(free_node_module, "free_mode_agent", agent)
    state = {
        "user_profile": _valid_profile(),
        "extracted_job": _valid_job(),
        "free_cache_key": None,
        "errors": [],
        "warnings": [],
        "should_stop": False,
    }

    result = await free_mode_node(state)

    assert result["current_stage"] == "awaiting_approval"
    assert result["needs_manual_review"] is True
    assert result["draft_email"].word_count in range(150, 251)
    assert result["draft_email"].body.count("Acme") > 0
    agent.match_and_draft.assert_awaited_once()


@pytest.mark.asyncio
async def test_free_mode_node_returns_no_email_when_not_recommended(monkeypatch):
    response = FreeModeOutput(
        recommendation="do_not_apply",
        company="Acme",
        job_title="Senior Engineer",
        matching=MatchingResult(recommendation="poor_fit", match_score=2.0),
        email_subject=None,
        email_body=None,
    )
    agent = SimpleNamespace(match_and_draft=AsyncMock(return_value=response))
    monkeypatch.setattr(free_node_module, "free_mode_agent", agent)
    state = {
        "user_profile": _valid_profile(),
        "extracted_job": _valid_job(),
        "free_cache_key": None,
        "errors": [],
        "warnings": [],
        "should_stop": False,
    }

    result = await free_mode_node(state)

    assert result["current_stage"] == "not_recommended"
    assert result.get("draft_email") is None


@pytest.mark.asyncio
async def test_free_mode_node_rejects_claims_about_missing_skills(monkeypatch):
    body = "I have professional Java experience. " + _long_factual_body()
    response = FreeModeOutput(
        recommendation="apply",
        company="Acme",
        job_title="Senior Engineer",
        matching=MatchingResult(
            recommendation="apply",
            match_score=8.0,
            missing_skills=["Java"],
        ),
        email_subject="Application for Senior Engineer at Acme",
        email_body=body,
    )
    agent = SimpleNamespace(match_and_draft=AsyncMock(return_value=response))
    monkeypatch.setattr(free_node_module, "free_mode_agent", agent)
    state = {
        "user_profile": _valid_profile(),
        "extracted_job": _valid_job(),
        "free_cache_key": None,
        "errors": [],
        "warnings": [],
        "should_stop": False,
    }

    result = await free_mode_node(state)

    assert result["current_stage"] == "failed"
    assert any("missing skill 'Java'" in error for error in result["errors"])
    assert result.get("draft_email") is None
    agent.match_and_draft.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("free_llm", "expected_nodes", "excluded_nodes"),
    [
        (False, {"matcher_node", "generator_node", "corrector_node", "evaluator_node"}, {"free_mode_node"}),
        (True, {"free_mode_node"}, {"matcher_node", "generator_node", "corrector_node", "evaluator_node"}),
    ],
)
async def test_graph_selects_standard_or_free_workflow(
    monkeypatch,
    free_llm,
    expected_nodes,
    excluded_nodes,
):
    monkeypatch.setattr(settings, "free_llm", free_llm)
    monkeypatch.setattr(settings, "langgraph_checkpoint_db", ":memory:")
    monkeypatch.setattr(graph_builder, "_app_graph", None)
    graph = await graph_builder.build_application_graph()
    try:
        node_names = set(graph.get_graph().nodes)
        assert expected_nodes <= node_names
        assert excluded_nodes.isdisjoint(node_names)
    finally:
        await graph_builder._checkpointer_context.__aexit__(None, None, None)
        monkeypatch.setattr(graph_builder, "_checkpointer_context", None)
        monkeypatch.setattr(graph_builder, "_app_graph", None)


def test_free_prompt_has_hallucination_and_manual_review_rules():
    assert "Use only facts explicitly present in PROFILE" in FREE_MODE_PROMPT
    assert "Never claim any skill listed in" in FREE_MODE_PROMPT
    assert "manual review" in FREE_MODE_PROMPT
