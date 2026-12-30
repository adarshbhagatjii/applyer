import asyncio

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api import routes_explore
from app.auth import get_current_user
from app.db.models import Base, UserModel, UserProfileModel
from app.db.session import get_db
from app.db.shared_jobs import save_shared_job
from app.schemas.api_models import ApplicationStartResponse
from app.schemas.job_info import JobInfo


def test_second_user_can_view_and_apply_with_their_own_profile(tmp_path, monkeypatch):
    async def setup_database():
        engine = create_async_engine(
            f"sqlite+aiosqlite:///{tmp_path / 'explore-api.sqlite'}",
            poolclass=NullPool,
        )
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with session_factory() as db:
            owner = UserModel(name="Owner", email="owner@example.com", password_hash="hash")
            applicant = UserModel(
                name="Applicant",
                email="applicant@example.com",
                password_hash="hash",
            )
            reporter = UserModel(
                name="Reporter",
                email="reporter@example.com",
                password_hash="hash",
            )
            db.add_all([owner, applicant, reporter])
            await db.flush()
            db.add_all(
                [
                    UserProfileModel(
                        user_id=owner.id,
                        full_name="Owner Private Name",
                        email=owner.email,
                        profile_data={
                            "full_name": "Owner Private Name",
                            "email": owner.email,
                        },
                        is_active=True,
                    ),
                    UserProfileModel(
                        user_id=applicant.id,
                        full_name="Applicant Private Name",
                        email=applicant.email,
                        profile_data={
                            "full_name": "Applicant Private Name",
                            "email": applicant.email,
                        },
                        is_active=True,
                    ),
                ]
            )
            await db.flush()
            shared = await save_shared_job(
                db,
                user=owner,
                job=JobInfo(
                    company="Northstar Labs",
                    job_title="Frontend Engineer",
                    job_description=(
                        "From: owner@example.com\n"
                        "Hi Owner Private Name, sharing a personal note.\n"
                        "Build accessible React applications."
                    ),
                    hr_emails=["jobs@northstar.example"],
                    required_skills=["React"],
                ),
                private_values=("Owner Private Name", owner.email),
            )
            link_only = await save_shared_job(
                db,
                user=owner,
                job=JobInfo(
                    company="Other Labs",
                    job_title="Research Engineer",
                    job_description="Research role details.",
                    apply_link="https://jobs.example/research",
                ),
            )
            await db.commit()
        return engine, session_factory, owner, applicant, reporter, shared, link_only

    engine, session_factory, owner, applicant, reporter, shared, link_only = asyncio.run(
        setup_database()
    )
    active_user = {"user": applicant}
    workflow_calls = []

    async def override_db():
        async with session_factory() as db:
            yield db
            await db.commit()

    async def mock_start_workflow(state, profile_model, user, _db, _request_api_key):
        workflow_calls.append((user.id, profile_model.email, state["extracted_job"].company))
        return ApplicationStartResponse(
            thread_id=f"thread-{user.id}",
            status="awaiting_approval",
            message="Application workflow started",
        )

    monkeypatch.setattr(routes_explore, "start_user_workflow", mock_start_workflow)
    test_app = FastAPI()
    test_app.include_router(routes_explore.router)
    test_app.dependency_overrides[get_db] = override_db
    test_app.dependency_overrides[get_current_user] = lambda: active_user["user"]

    try:
        with TestClient(test_app) as client:
            response = client.get("/explore")
            assert response.status_code == 200
            payload = response.json()
            assert payload["total"] == 2
            job = next(item for item in payload["jobs"] if item["id"] == shared.id)
            assert job["company"] == "Northstar Labs"
            assert "posted_by_user_id" not in job
            assert "Owner Private Name" not in response.text
            assert "owner@example.com" not in response.text
            assert "sharing a personal note" not in response.text

            active_user["user"] = applicant
            apply_response = client.post(f"/explore/{shared.id}/apply")
            assert apply_response.status_code == 200
            assert apply_response.json()["thread_id"] == f"thread-{applicant.id}"
            assert workflow_calls == [
                (applicant.id, "applicant@example.com", "Northstar Labs")
            ]

            applied_job = client.get(f"/explore/{shared.id}")
            assert applied_job.json()["applied"] is True
            link_response = client.post(f"/explore/{link_only.id}/apply")
            assert link_response.status_code == 200
            assert link_response.json()["apply_link"] == "https://jobs.example/research"
            assert link_response.json()["thread_id"] is None
            assert len(workflow_calls) == 1

            first_report = client.post(f"/explore/{shared.id}/report", json={})
            assert first_report.status_code == 200
            assert first_report.json()["reports"] == 1
            assert client.post(f"/explore/{shared.id}/report", json={}).status_code == 409

            active_user["user"] = owner
            second_report = client.post(f"/explore/{shared.id}/report", json={})
            assert second_report.json()["reports"] == 2
            active_user["user"] = reporter
            third_report = client.post(f"/explore/{shared.id}/report", json={})
            assert third_report.json()["status"] == "hidden"
            assert client.get(f"/explore/{shared.id}").status_code == 404

            active_user["user"] = applicant
            assert client.delete(f"/explore/{link_only.id}").status_code == 404
            active_user["user"] = owner
            assert client.delete(f"/explore/{link_only.id}").status_code == 204
    finally:
        asyncio.run(engine.dispose())
