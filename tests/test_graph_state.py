from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from app.graph.state import get_corrected_draft, get_final_email
from app.schemas.email import CorrectedEmail, EmailCritique, EmailDraft
from app.schemas.profile import Certification, Project, UserProfile


def test_get_corrected_draft_accepts_pydantic_object():
    corrected = CorrectedEmail(
        critique=EmailCritique(),
        corrected_draft=EmailDraft(subject="Application", body="Hello from my application."),
    )
    state = {"corrected_email": corrected}

    assert get_corrected_draft(state).subject == "Application"
    assert get_final_email(state).subject == "Application"


def test_get_corrected_draft_accepts_dictionary():
    state = {
        "corrected_email": {
            "corrected_draft": {
                "subject": "Edited subject",
                "body": "Edited email body",
            }
        }
    }

    assert get_corrected_draft(state).subject == "Edited subject"


def test_user_profile_with_urls_serializes_in_langgraph_checkpoint():
    profile = UserProfile(
        full_name="Ada Lovelace",
        email="ada@example.com",
        linkedin_url="https://www.linkedin.com/in/ada-lovelace",
        github_url="https://github.com/ada",
        portfolio_url="https://ada.example.com",
        other_urls=["https://notes.example.com"],
        projects=[
            Project(
                name="Analytical Engine",
                description="First algorithm",
                url="https://engine.example.com",
            )
        ],
        certifications=[
            Certification(
                name="Math Fellow",
                issuing_organization="Royal Society",
                credential_url="https://certs.example.com/1",
            )
        ],
    )
    serde = JsonPlusSerializer()
    type_, encoded = serde.dumps_typed({"user_profile": profile})
    decoded = serde.loads_typed((type_, encoded))

    restored = decoded["user_profile"]
    assert str(restored.linkedin_url) == "https://www.linkedin.com/in/ada-lovelace"
    assert str(restored.github_url) == "https://github.com/ada"
    assert str(restored.projects[0].url) == "https://engine.example.com/"
    assert str(restored.certifications[0].credential_url) == "https://certs.example.com/1"
