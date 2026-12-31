"""Authenticated shared job board routes."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import Text, cast, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.db.models import (
    SharedJobApplicationModel,
    SharedJobModel,
    SharedJobReportModel,
    UserModel,
)
from app.db.session import get_db
from app.graph import create_initial_state
from app.schemas.job_info import JobInfo
from app.api.routes_apply import start_user_workflow
from app.db import get_active_profile


router = APIRouter(prefix="/explore", tags=["Explore"])


class SharedJobResponse(BaseModel):
    id: int
    title: str
    company: str
    location: Optional[str] = None
    work_mode: Optional[str] = None
    employment_type: Optional[str] = None
    experience: Optional[str] = None
    salary: Optional[str] = None
    skills: Optional[list[str]] = None
    requirements: Optional[list[str]] = None
    responsibilities: Optional[list[str]] = None
    description: Optional[str] = None
    recipient_email: Optional[str] = None
    apply_link: Optional[str] = None
    deadline: Optional[datetime] = None
    status: str
    created_at: datetime
    applied: bool = False


class SharedJobListResponse(BaseModel):
    jobs: list[SharedJobResponse]
    total: int
    limit: int
    offset: int


class ReportRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)


class ReportResponse(BaseModel):
    reported: bool
    reports: int
    status: str


class ApplySharedJobResponse(BaseModel):
    thread_id: Optional[str] = None
    apply_link: Optional[str] = None
    status: str
    message: str
    applied: bool = False


def _active_job_query():
    return select(SharedJobModel).where(
        SharedJobModel.status == "active",
        (SharedJobModel.deadline.is_(None))
        | (SharedJobModel.deadline >= datetime.utcnow()),
    )


async def _expire_jobs(db: AsyncSession) -> None:
    now = datetime.utcnow()
    await db.execute(
        update(SharedJobModel)
        .where(
            SharedJobModel.status == "active",
            SharedJobModel.deadline.is_not(None),
            SharedJobModel.deadline < now,
        )
        .values(status="expired", updated_at=now)
    )


def _public_job(job: SharedJobModel, applied: bool) -> SharedJobResponse:
    return SharedJobResponse(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        work_mode=job.work_mode,
        employment_type=job.employment_type,
        experience=job.experience,
        salary=job.salary,
        skills=job.skills,
        requirements=job.requirements,
        responsibilities=job.responsibilities,
        description=job.description,
        recipient_email=job.recipient_email,
        apply_link=job.apply_link,
        deadline=job.deadline,
        status=job.status,
        created_at=job.created_at,
        applied=applied,
    )


async def _applied_job_ids(
    db: AsyncSession,
    user_id: int,
    job_ids: list[int],
) -> set[int]:
    if not job_ids:
        return set()
    result = await db.scalars(
        select(SharedJobApplicationModel.shared_job_id).where(
            SharedJobApplicationModel.user_id == user_id,
            SharedJobApplicationModel.shared_job_id.in_(job_ids),
        )
    )
    return set(result.all())


async def _get_active_job(db: AsyncSession, job_id: int) -> SharedJobModel:
    await _expire_jobs(db)
    job = await db.scalar(_active_job_query().where(SharedJobModel.id == job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Explore job not found")
    return job


@router.get("", response_model=SharedJobListResponse)
async def list_explore_jobs(
    search: Optional[str] = Query(default=None, max_length=200),
    location: Optional[str] = Query(default=None, max_length=200),
    work_mode: Optional[str] = Query(default=None, max_length=80),
    skill: Optional[str] = Query(default=None, max_length=100),
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> SharedJobListResponse:
    await _expire_jobs(db)
    query = _active_job_query()
    if search:
        term = f"%{search.strip()}%"
        query = query.where(
            SharedJobModel.title.ilike(term)
            | SharedJobModel.company.ilike(term)
            | SharedJobModel.description.ilike(term)
        )
    if location:
        query = query.where(SharedJobModel.location.ilike(f"%{location.strip()}%"))
    if work_mode:
        query = query.where(func.lower(SharedJobModel.work_mode) == work_mode.strip().lower())
    if skill:
        query = query.where(cast(SharedJobModel.skills, Text).ilike(f"%{skill.strip()}%"))

    total_query = select(func.count()).select_from(query.subquery())
    total = int(await db.scalar(total_query) or 0)
    jobs = list(
        (
            await db.scalars(
                query.order_by(SharedJobModel.created_at.desc(), SharedJobModel.id.desc())
                .limit(limit)
                .offset(offset)
            )
        ).all()
    )
    applied_ids = await _applied_job_ids(db, user.id, [job.id for job in jobs])
    return SharedJobListResponse(
        jobs=[_public_job(job, job.id in applied_ids) for job in jobs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{job_id}", response_model=SharedJobResponse)
async def get_explore_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> SharedJobResponse:
    job = await _get_active_job(db, job_id)
    applied_ids = await _applied_job_ids(db, user.id, [job.id])
    return _public_job(job, job.id in applied_ids)


@router.post("/{job_id}/report", response_model=ReportResponse)
async def report_explore_job(
    job_id: int,
    payload: ReportRequest,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> ReportResponse:
    job = await _get_active_job(db, job_id)
    try:
        async with db.begin_nested():
            db.add(
                SharedJobReportModel(
                    shared_job_id=job.id,
                    user_id=user.id,
                    reason=payload.reason,
                )
            )
            await db.flush()
    except IntegrityError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already reported this job",
        ) from error

    reports = int(
        await db.scalar(
            select(func.count()).select_from(SharedJobReportModel).where(
                SharedJobReportModel.shared_job_id == job.id
            )
        )
        or 0
    )
    if reports >= 3:
        job.status = "hidden"
    return ReportResponse(reported=True, reports=reports, status=job.status)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_explore_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
) -> None:
    job = await db.get(SharedJobModel, job_id)
    if job is None or job.posted_by_user_id != user.id:
        raise HTTPException(status_code=404, detail="Explore job not found")

    await db.execute(
        SharedJobReportModel.__table__.delete().where(
            SharedJobReportModel.shared_job_id == job_id
        )
    )
    await db.execute(
        SharedJobApplicationModel.__table__.delete().where(
            SharedJobApplicationModel.shared_job_id == job_id
        )
    )
    await db.delete(job)


@router.post("/{job_id}/apply", response_model=ApplySharedJobResponse)
async def apply_to_explore_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    user: UserModel = Depends(get_current_user),
    request_api_key: Optional[str] = Header(default=None, alias="X-LLM-API-Key"),
) -> ApplySharedJobResponse:
    job = await _get_active_job(db, job_id)
    previous = await db.scalar(
        select(SharedJobApplicationModel).where(
            SharedJobApplicationModel.shared_job_id == job.id,
            SharedJobApplicationModel.user_id == user.id,
        )
    )
    if previous is not None:
        return ApplySharedJobResponse(
            thread_id=previous.workflow_thread_id,
            apply_link=job.apply_link if not previous.workflow_thread_id else None,
            status="already_applied",
            message="You have already applied to this Explore job.",
            applied=True,
        )

    if not job.recipient_email:
        if not job.apply_link:
            raise HTTPException(status_code=409, detail="This job has no application method")
        db.add(
            SharedJobApplicationModel(
                shared_job_id=job.id,
                user_id=user.id,
            )
        )
        await db.flush()
        return ApplySharedJobResponse(
            apply_link=job.apply_link,
            status="external_application",
            message="Open the employer's application link and verify the posting before applying.",
            applied=True,
        )

    profile_model = await get_active_profile(db, user_id=user.id)
    if profile_model is None:
        raise HTTPException(
            status_code=400,
            detail="No profile found. Please upload a resume first.",
        )

    job_info = JobInfo(
        company=job.company,
        job_title=job.title,
        location=job.location,
        work_mode=job.work_mode,
        job_description=job.description or "Job description unavailable",
        hr_emails=[job.recipient_email],
        required_skills=job.skills or [],
        requirements=job.requirements,
        responsibilities=job.responsibilities,
        experience_required=job.experience,
        salary_range=job.salary,
        job_type=job.employment_type,
        application_deadline=job.deadline,
        apply_link=job.apply_link,
    )
    workflow_text = f"{job.title} at {job.company}\n{job.description or ''}"
    initial_state = create_initial_state(text=workflow_text)
    initial_state["extracted_job"] = job_info
    initial_state["skip_extraction"] = True
    response = await start_user_workflow(
        initial_state, profile_model, user, db, request_api_key
    )
    if response.status != "failed":
        db.add(
            SharedJobApplicationModel(
                shared_job_id=job.id,
                user_id=user.id,
                workflow_thread_id=response.thread_id,
            )
        )
        await db.flush()
    return ApplySharedJobResponse(
        thread_id=response.thread_id,
        status=response.status,
        message=response.message,
        applied=response.status != "failed",
    )
