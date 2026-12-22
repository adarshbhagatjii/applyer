"""
Corrector Agent - Email critique and improvement.

Reviews email drafts and provides corrections.
"""

from pathlib import Path

from langchain_core.prompts import ChatPromptTemplate

from app.schemas.email import CorrectedEmail, EmailDraft
from app.schemas.job_info import JobInfo
from app.schemas.profile import UserProfile
from app.utils.llm_factory import get_llm
from app.utils.logging import agent_logger
from app.utils.prompts import escape_prompt_braces
from app.utils.structured_output import invoke_structured_prompt, LLMAgentError
from app.utils.prompts import compact_json


class CorrectorAgent:
    """
    Review and correct email drafts.
    
    Identifies grammar, tone, hallucination, and instruction compliance issues,
    then provides corrected versions.
    """
    
    def __init__(self):
        """Initialize corrector agent."""
        self.logger = agent_logger
        
        # Load system prompt
        self.system_prompt = self._load_prompt()
    
    def _load_prompt(self) -> str:
        """Load corrector system prompt from file."""
        prompt_path = Path(__file__).parent.parent / "prompts" / "corrector_prompt.md"
        
        try:
            with open(prompt_path, "r") as f:
                return escape_prompt_braces(f.read())
        except Exception as e:
            self.logger.warning(f"Could not load corrector prompt: {e}")
            return "You are an email editor. Review the draft and provide corrections."
    
    async def correct(
        self,
        draft: EmailDraft,
        profile: UserProfile,
        job_info: JobInfo
    ) -> CorrectedEmail:
        """
        Review and correct email draft.
        
        Args:
            draft: Email draft to review.
            profile: User profile (for fact-checking).
            job_info: Job information (for instruction compliance).
            
        Returns:
            Critique and corrected email.
        """
        self.logger.info(
            "Reviewing email draft",
            company=job_info.company,
            subject_length=len(draft.subject),
            word_count=draft.word_count
        )
        
        try:
            context = self._prepare_context(draft, profile, job_info)
            
            # Create prompt
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_prompt),
                ("human", "Correct draft and return critique plus corrected_draft.\nCONTEXT:{context}")
            ])
            result = await invoke_structured_prompt(
                prompt, {"context": context},
                CorrectedEmail, temperature=0.2, max_tokens=4000, agent_name="Corrector"
            )
            
            self.logger.info(
                "Correction complete",
                issue_count=result.critique.issue_count(),
                has_critical=result.critique.has_critical_issues(),
                changes=len(result.changes_made)
            )
            
            return result
        
        except Exception as e:
            self.logger.error(f"Correction failed: {e}", exc_info=True)
            
            raise LLMAgentError(f"Correction failed: {e}") from e
    
    def _prepare_context(
        self,
        draft: EmailDraft,
        profile: UserProfile,
        job_info: JobInfo
    ) -> str:
        """Prepare context for correction."""
        payload = {
            "draft": {"subject": draft.subject, "body": draft.body[:1800]},
            "profile": {
                "name": profile.full_name,
                "email": profile.email,
                "experience_years": profile.get_total_experience_years(),
                "skills": profile.technical_skills[:20],
                "experience": [
                    {
                        "role": exp.position,
                        "company": exp.company,
                        "achievements": exp.achievements[:3],
                    }
                    for exp in profile.work_experience[:3]
                ],
            },
            "job": {
                "title": job_info.job_title,
                "company": job_info.company,
                "instructions": job_info.application_instructions,
                "job_code": job_info.job_code,
            },
            "rules": [
                "Fix grammar, tone, length and spam risk",
                "Only retain profile-backed claims",
                "Follow every application instruction",
                "Return critique and corrected_draft",
            ],
        }
        return compact_json(payload)


# Global instance
corrector_agent = CorrectorAgent()
