import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.models import Base, SharedJobModel, UserModel
from app.db.shared_jobs import save_shared_job
from app.schemas.job_info import JobInfo


@pytest.mark.asyncio
async def test_shared_job_save_is_idempotent_and_filters_private_content(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'explore.sqlite'}")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with session_factory() as db:
        user = UserModel(
            name="Ada Lovelace",
            email="ada@example.com",
            password_hash="test-hash",
        )
        db.add(user)
        await db.flush()
        job = JobInfo(
            company="Northstar Labs",
            job_title="Senior Frontend Engineer",
            job_description=(
                "Forwarded message\n"
                "From: private.sender@example.com\n"
                "Hi Ada, this is a personal note.\n"
                "Build accessible React interfaces.\n"
                "Contact hiring@northstar.example."
            ),
            hr_emails=["ada@example.com", "hiring@northstar.example"],
            required_skills=["React"],
            responsibilities=["Build accessible interfaces"],
        )

        saved = await save_shared_job(
            db,
            user=user,
            job=job,
            private_values=("Ada Lovelace", "ada@example.com"),
        )
        duplicate = await save_shared_job(
            db,
            user=user,
            job=JobInfo(
                company=" northSTAR labs ",
                job_title="senior frontend engineer",
                job_description="Another copy of the same role.",
                hr_emails=["HIRING@NORTHSTAR.EXAMPLE"],
            ),
        )
        await db.commit()

        rows = list((await db.scalars(select(SharedJobModel))).all())
        assert saved is not None
        assert duplicate is None
        assert len(rows) == 1
        assert "private.sender@example.com" not in rows[0].description
        assert "hiring@northstar.example" not in rows[0].description
        assert "Ada Lovelace" not in rows[0].description
        assert rows[0].recipient_email == "hiring@northstar.example"
        assert rows[0].skills == ["React"]

    await engine.dispose()


@pytest.mark.asyncio
async def test_shared_job_requires_job_identity_and_application_method(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'explore.sqlite'}")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with session_factory() as db:
        user = UserModel(name="User Two", email="two@example.com", password_hash="hash")
        db.add(user)
        await db.flush()

        no_contact = JobInfo(
            company="Northstar Labs",
            job_title="Engineer",
            job_description="Build things.",
        )
        missing_company = JobInfo(
            company="Unknown company",
            job_title="Engineer",
            job_description="Build things.",
            apply_link="https://jobs.example/apply/1",
        )
        unsafe_link = JobInfo(
            company="Northstar Labs",
            job_title="Engineer",
            job_description="Build things.",
            apply_link="javascript:alert(1)",
        )

        assert await save_shared_job(db, user=user, job=no_contact) is None
        assert await save_shared_job(db, user=user, job=missing_company) is None
        assert await save_shared_job(db, user=user, job=unsafe_link) is None
        link_job = JobInfo(
            company="Northstar Labs",
            job_title="Engineer",
            job_description="Job details.",
            apply_link=(
                "https://jobs.example/apply?job=42&email=ada%40example.com"
                "&token=private-token"
            ),
        )
        assert link_job.is_complete()
        saved = await save_shared_job(db, user=user, job=link_job)
        assert saved is not None
        assert saved.apply_link == "https://jobs.example/apply?job=42"
        duplicate_link = JobInfo(
            company="Northstar Labs",
            job_title="Engineer",
            job_description="Another copy.",
            apply_link="HTTPS://JOBS.EXAMPLE/apply?job=42",
        )
        assert await save_shared_job(db, user=user, job=duplicate_link) is None

    await engine.dispose()
