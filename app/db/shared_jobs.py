"""Persistence helpers for privacy-filtered community job postings."""

import hashlib
import html
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import SharedJobModel, UserModel
from app.schemas.job_info import JobInfo


_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d().\s-]{7,}\d)(?!\w)")
_URL_RE = re.compile(r"\b(?:https?://|www\.)\S+", re.I)
_HTML_TAG_RE = re.compile(r"<[^>]*>")
_PRIVATE_LINE_RE = re.compile(
    r"^\s*(?:"
    r"(?:begin\s+)?forwarded message|forwarded by|fwd?:|from:|to:|cc:|bcc:|sent:|date:|subject:|"
    r"on .{1,160} wrote:|"
    r"hi(?:\s+.{1,80})?[,!:]|hello(?:\s+.{1,80})?[,!:]|"
    r"hey(?:\s+.{1,80})?[,!:]|dear(?:\s+.{1,80})?[,:]|"
    r"thanks?[,!:]?$|thank you[.!]?$|best(?: regards)?[,!]?$|"
    r"regards[,!]?$|cheers[,!]?$|"
    r"sharing this|thought you might|please see|let me know|"
    r"can you|i found|this came across|i am |i'm |my name is|my profile|my resume|my cv"
    r")",
    re.I,
)


def _normalize(value: str) -> str:
    return " ".join(value.casefold().split())


def _safe_apply_link(value: str | None) -> str | None:
    if not value:
        return None
    candidate = value.strip()
    parsed = urlsplit(candidate)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or parsed.username
        or parsed.password
    ):
        return None
    safe_query = urlencode(
        [
            (key, item)
            for key, item in parse_qsl(parsed.query, keep_blank_values=True)
            if not re.search(
                r"email|phone|mobile|token|auth|session|secret|password|user|name",
                key,
                re.I,
            )
            and not _EMAIL_RE.search(item)
            and not _PHONE_RE.search(item)
        ]
    )
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, safe_query, ""))


def _clean_text(value: str | None, private_values: tuple[str, ...]) -> str | None:
    if not value:
        return None
    lines = []
    for line in value.splitlines():
        cleaned = line.strip()
        if (
            not cleaned
            or _PRIVATE_LINE_RE.match(cleaned)
            or any(
                private_value
                and len(private_value.strip()) >= 3
                and private_value.strip().casefold() in cleaned.casefold()
                for private_value in private_values
            )
        ):
            continue
        lines.append(cleaned)
    result = html.unescape(_HTML_TAG_RE.sub("", "\n".join(lines)))
    result = _EMAIL_RE.sub("[contact removed]", result)
    result = _PHONE_RE.sub("[contact removed]", result)
    result = _URL_RE.sub("[link removed]", result)
    for private_value in private_values:
        if private_value and len(private_value.strip()) >= 3:
            result = re.sub(
                re.escape(private_value.strip()),
                "[personal detail removed]",
                result,
                flags=re.IGNORECASE,
            )
    result = re.sub(r"[ \t]+\n", "\n", result).strip()
    return result or None


def _normalize_apply_link(value: str) -> str:
    parsed = urlsplit(value)
    query = urlencode(
        sorted(parse_qsl(parsed.query, keep_blank_values=True), key=lambda item: (item[0], item[1]))
    )
    return urlunsplit(
        (
            parsed.scheme.casefold(),
            parsed.netloc.casefold(),
            parsed.path,
            query,
            "",
        )
    )


def _fingerprint(company: str, title: str, email: str | None, link: str | None) -> str:
    if email:
        target = email.strip().casefold()
    elif link:
        target = _normalize_apply_link(link)
    else:
        target = ""
    value = "|".join((_normalize(company), _normalize(title), target))
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _clean_list(values: list[str] | None, private_values: tuple[str, ...]) -> list[str] | None:
    if values is None:
        return None
    cleaned = [
        item
        for value in values
        if (item := _clean_text(value, private_values))
    ]
    return cleaned or None


async def save_shared_job(
    db: AsyncSession,
    *,
    user: UserModel,
    job: JobInfo,
    private_values: tuple[str, ...] = (),
) -> SharedJobModel | None:
    """Save a job if it is shareable; return None for incomplete or duplicate jobs."""
    company = _clean_text(job.company, private_values)
    title = _clean_text(job.job_title, private_values)
    if not company or not title:
        return None
    if _normalize(company) == "unknown company" or _normalize(title) == "unknown job title":
        return None

    private_emails = {value.strip().casefold() for value in private_values}
    email = next(
        (
            str(candidate)
            for candidate in job.hr_emails
            if str(candidate).casefold() not in private_emails
        ),
        None,
    )
    link = _safe_apply_link(job.apply_link)
    if not email and not link:
        return None
    fingerprint = _fingerprint(company, title, email, link)

    existing = await db.scalar(
        select(SharedJobModel).where(SharedJobModel.fingerprint == fingerprint)
    )
    if existing is not None:
        return None

    shared_job = SharedJobModel(
        posted_by_user_id=user.id,
        title=title,
        company=company,
        location=_clean_text(job.location, private_values),
        work_mode=_clean_text(job.work_mode, private_values),
        employment_type=_clean_text(job.job_type, private_values),
        experience=_clean_text(job.experience_required, private_values),
        salary=_clean_text(job.salary_range, private_values),
        skills=_clean_list(
            list(dict.fromkeys(job.required_skills + job.preferred_skills)),
            private_values,
        ),
        requirements=_clean_list(job.requirements, private_values),
        responsibilities=_clean_list(job.responsibilities, private_values),
        description=(
            None
            if _normalize(job.job_description) == "job description unavailable"
            else _clean_text(job.job_description, private_values)
        ),
        recipient_email=email,
        apply_link=link,
        deadline=job.application_deadline,
        fingerprint=fingerprint,
        status="active",
    )

    try:
        async with db.begin_nested():
            db.add(shared_job)
            await db.flush()
    except IntegrityError:
        duplicate = await db.scalar(
            select(SharedJobModel).where(SharedJobModel.fingerprint == fingerprint)
        )
        if duplicate is not None:
            return None
        raise
    return shared_job
