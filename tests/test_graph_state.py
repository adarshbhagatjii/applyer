from app.graph.state import get_corrected_draft, get_final_email
from app.schemas.email import CorrectedEmail, EmailCritique, EmailDraft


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
