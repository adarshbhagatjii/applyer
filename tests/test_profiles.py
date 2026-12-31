import asyncio
from io import BytesIO

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from starlette.datastructures import UploadFile

from app.api import routes_profile
from app.config import settings
from app.db.crud import ProfileEmailConflictError, create_or_update_profile
from app.db.models import Base, UserModel, UserProfileModel
from app.schemas.profile import UserProfile


@pytest.mark.parametrize("existing_user_id", [None, 1])
def test_profile_upload_updates_legacy_or_owned_profile(tmp_path, existing_user_id):
    async def run_test():
        engine = create_async_engine(
            f"sqlite+aiosqlite:///{tmp_path / 'profiles.sqlite'}"
        )
        session_factory = async_sessionmaker(engine, expire_on_commit=False)

        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        async with session_factory() as db:
            existing = UserProfileModel(
                user_id=existing_user_id,
                full_name="Old Name",
                email="person@example.com",
                profile_data={"full_name": "Old Name", "email": "person@example.com"},
                is_active=True,
            )
            db.add(existing)
            await db.commit()

            updated = await create_or_update_profile(
                db,
                UserProfile(full_name="New Name", email="person@example.com"),
                resume_path="new-resume.pdf",
                resume_filename="resume.pdf",
                user_id=1,
            )
            await db.commit()

            profiles = (await db.execute(select(UserProfileModel))).scalars().all()
            assert len(profiles) == 1
            assert updated.id == existing.id
            assert updated.user_id == 1
            assert updated.full_name == "New Name"
            assert updated.resume_file_path == "new-resume.pdf"

        await engine.dispose()

    asyncio.run(run_test())


def test_profile_upload_rejects_profile_owned_by_another_user(tmp_path):
    async def run_test():
        engine = create_async_engine(
            f"sqlite+aiosqlite:///{tmp_path / 'profiles.sqlite'}"
        )
        session_factory = async_sessionmaker(engine, expire_on_commit=False)

        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        async with session_factory() as db:
            db.add(
                UserProfileModel(
                    user_id=2,
                    full_name="Owner Two",
                    email="person@example.com",
                    profile_data={
                        "full_name": "Owner Two",
                        "email": "person@example.com",
                    },
                    is_active=True,
                )
            )
            await db.commit()

            with pytest.raises(ProfileEmailConflictError):
                await create_or_update_profile(
                    db,
                    UserProfile(full_name="Owner One", email="person@example.com"),
                    user_id=1,
                )

        await engine.dispose()

    asyncio.run(run_test())


def test_resume_upload_returns_conflict_for_another_users_profile(tmp_path, monkeypatch):
    async def run_test():
        engine = create_async_engine(
            f"sqlite+aiosqlite:///{tmp_path / 'profiles.sqlite'}"
        )
        session_factory = async_sessionmaker(engine, expire_on_commit=False)

        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        async with session_factory() as db:
            db.add(
                UserProfileModel(
                    user_id=2,
                    full_name="Owner Two",
                    email="person@example.com",
                    profile_data={
                        "full_name": "Owner Two",
                        "email": "person@example.com",
                    },
                    is_active=True,
                )
            )
            await db.commit()

            with pytest.raises(HTTPException) as error:
                await routes_profile.upload_resume(
                    file=UploadFile(filename="resume.pdf", file=BytesIO(b"resume")),
                    email=None,
                    db=db,
                    user=UserModel(
                        id=1,
                        name="Owner One",
                        email="owner-one@example.com",
                        password_hash="test",
                    ),
                )

            assert error.value.status_code == 409
            assert not list(tmp_path.glob("*.pdf"))

        await engine.dispose()

    monkeypatch.setattr(settings, "resume_upload_dir", tmp_path)
    monkeypatch.setattr(
        routes_profile,
        "parse_resume",
        lambda *_args, **_kwargs: UserProfile(
            full_name="Owner One",
            email="person@example.com",
        ),
    )
    asyncio.run(run_test())
