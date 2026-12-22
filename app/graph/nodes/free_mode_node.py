"""Single-call match, draft, and deterministic checks for free LLM mode."""

import re

from pydantic import EmailStr, TypeAdapter, ValidationError

from app.agents.free_mode import free_mode_agent
from app.graph.state import ApplicationState
from app.schemas.email import EmailDraft
from app.schemas.free_mode import FreeModeOutput
from app.utils.free_mode_cache import free_mode_cache
from app.utils.logging import graph_logger


_EMAIL_ADAPTER = TypeAdapter(EmailStr)
_PLACEHOLDER_RE = re.compile(
    r"\[[^\]]+\]|\{\{?[^}]+\}?\}|<[^>]+>|"
    r"\b(?:TODO|TBD|TBC|PLACEHOLDER|INSERT)\b|"
    r"\b(?:your[_ ](?:name|company|email|phone)|candidate[_ ]name|company[_ ]name)\b",
    flags=re.IGNORECASE,
)


def _normalized(value: str) -> str:
    return " ".join(value.casefold().split())


def _contains(value: str, expected: str) -> bool:
    return _normalized(expected) in _normalized(value)


def _mentions_skill(body: str, skill: str) -> bool:
    escaped = re.escape(skill.strip())
    return bool(
        escaped
        and re.search(rf"(?<!\w){escaped}(?!\w)", body, flags=re.IGNORECASE)
    )


def _trim_to_word_limit(body: str, limit: int) -> str:
    words = body.split()
    if len(words) <= limit:
        return body.strip()

    sentences = re.findall(r"[^.!?]+[.!?]+|[^.!?]+$", body.strip())
    kept: list[str] = []
    count = 0
    for sentence in sentences:
        sentence_words = sentence.split()
        if count + len(sentence_words) > limit:
            break
        kept.append(sentence.strip())
        count += len(sentence_words)

    if count:
        return " ".join(kept)
    return " ".join(words[:limit]).rstrip(".,;:") + "."


async def free_mode_node(state: ApplicationState) -> ApplicationState:
    """Run the combined LLM step and approve only code-checked drafts."""
    state["current_stage"] = "matching_generating"
    profile = state.get("user_profile")
    job_info = state.get("extracted_job")
    cache_key = state.get("free_cache_key")

    if not profile or not job_info:
        state["errors"].append("Missing profile or job information for free-mode matching")
        state["should_stop"] = True
        state["stop_reason"] = "missing_free_mode_data"
        state["current_stage"] = "failed"
        return state

    try:
        missing_job_fields = []
        if _normalized(job_info.company) in {"", "unknown company"}:
            missing_job_fields.append("company")
        if _normalized(job_info.job_title) in {"", "unknown job title"}:
            missing_job_fields.append("job title")
        if _normalized(job_info.job_description) in {
            "",
            "job description unavailable",
        }:
            missing_job_fields.append("job description")
        if not job_info.get_primary_email():
            missing_job_fields.append("recipient email")
        if missing_job_fields:
            state["errors"].append(
                f"Required job fields are missing: {', '.join(missing_job_fields)}"
            )
            state["should_stop"] = True
            state["stop_reason"] = "missing_free_mode_job_fields"
            state["current_stage"] = "failed"
            return state

        cached_output = (
            await free_mode_cache.get_step(cache_key, "combined_result")
            if cache_key
            else None
        )
        if cached_output is not None:
            output = FreeModeOutput.model_validate(cached_output)
            graph_logger.info("Reusing persisted free-mode match and draft")
        else:
            output = await free_mode_agent.match_and_draft(profile, job_info)
            if cache_key:
                await free_mode_cache.save_step(
                    cache_key,
                    "combined_result",
                    output.model_dump(mode="json"),
                )

        state["matching_result"] = output.matching
        state["free_recommendation"] = output.recommendation

        if (
            output.recommendation == "do_not_apply"
            or output.matching.recommendation == "poor_fit"
        ):
            state["draft_email"] = None
            state["needs_manual_review"] = False
            state["current_stage"] = "not_recommended"
            state["warnings"].append(
                "The profile is not recommended for this job; no email draft was created."
            )
            return state

        errors: list[str] = []
        if _normalized(output.company) != _normalized(job_info.company):
            errors.append("The match response returned a different company than the job posting")
        if _normalized(output.job_title) != _normalized(job_info.job_title):
            errors.append("The match response returned a different job title than the job posting")

        recipient = job_info.get_primary_email()
        if not recipient:
            errors.append("A valid application recipient email is required")
        else:
            try:
                recipient = _EMAIL_ADAPTER.validate_python(str(recipient))
            except ValidationError:
                errors.append("The application recipient email is invalid")

        subject = (output.email_subject or "").strip()
        body = (output.email_body or "").strip()
        if not body:
            errors.append("The generated email body is required")

        if not subject or (
            not _contains(subject, job_info.company)
            or not _contains(subject, job_info.job_title)
        ):
            subject = f"Application: {job_info.job_title} at {job_info.company}"
        if not subject:
            errors.append("The generated email subject is required")

        if body and (
            not _contains(body, job_info.company)
            or not _contains(body, job_info.job_title)
        ):
            body = (
                f"I am writing to express my interest in the {job_info.job_title} "
                f"position at {job_info.company}.\n\n{body}"
            )

        if body:
            body = _trim_to_word_limit(body, 250)
            word_count = len(body.split())
            if word_count < 150:
                errors.append(
                    f"The email body is {word_count} words; it must contain 150-250 words"
                )
            if word_count > 250:
                errors.append("The email body exceeds the 250-word limit")

            if _PLACEHOLDER_RE.search(body):
                errors.append("The email body contains an unresolved placeholder")

            for missing_skill in output.matching.missing_skills:
                if _mentions_skill(body, missing_skill):
                    errors.append(
                        f"The email mentions the missing skill '{missing_skill}'"
                    )

        if subject and _PLACEHOLDER_RE.search(subject):
            errors.append("The email subject contains an unresolved placeholder")

        if errors:
            state["errors"].extend(errors)
            state["should_stop"] = True
            state["stop_reason"] = "free_mode_checks_failed"
            state["current_stage"] = "failed"
            return state

        state["draft_email"] = EmailDraft(
            subject=subject,
            body=body,
            word_count=len(body.split()),
        )
        state["needs_manual_review"] = True
        state["awaiting_approval"] = True
        state["iteration_count"] = 1
        state["current_stage"] = "awaiting_approval"
        state["warnings"].append(
            "Free LLM mode: this draft needs manual review and will not be sent automatically."
        )
        graph_logger.info(
            "Free-mode draft passed code checks",
            word_count=len(body.split()),
            recipient=str(recipient),
            needs_manual_review=True,
        )
    except Exception as error:
        graph_logger.error(f"Free-mode matching and drafting failed: {error}", exc_info=True)
        state["errors"].append(f"Free-mode matching and drafting failed: {error}")
        state["should_stop"] = True
        state["stop_reason"] = "free_mode_error"
        state["current_stage"] = "failed"

    return state
