"""
Generator Agent - Tailored email generation.

Writes personalized application emails based on profile, job, and matching analysis.
"""

from pathlib import Path
from typing import Optional

from langchain_core.prompts import ChatPromptTemplate

from app.schemas.email import EmailDraft, MatchingResult
from app.schemas.job_info import JobInfo
from app.schemas.profile import UserProfile
from app.utils.llm_factory import get_llm
from app.utils.logging import agent_logger
from app.utils.prompts import escape_prompt_braces
from app.utils.structured_output import invoke_structured_prompt, LLMAgentError
from app.utils.prompts import compact_json


class GeneratorAgent:
    """
    Generate tailored job application emails.
    
    Creates personalized subject lines and email bodies based on profile-job fit.
    """
    
    def __init__(self):
        """Initialize generator agent."""
        self.logger = agent_logger
        
        # Load system prompt
        self.system_prompt = self._load_prompt()
    
    def _load_prompt(self) -> str:
        """Load generator system prompt from file."""
        prompt_path = Path(__file__).parent.parent / "prompts" / "generator_prompt.md"
        
        try:
            with open(prompt_path, "r") as f:
                return escape_prompt_braces(f.read())
        except Exception as e:
            self.logger.warning(f"Could not load generator prompt: {e}")
            return "You are a professional job application email writer. Write compelling, personalized application emails."
    
    async def generate(
        self,
        profile: UserProfile,
        job_info: JobInfo,
        matching: MatchingResult,
        feedback: Optional[str] = None,
        iteration: int = 1
    ) -> EmailDraft:
        """
        Generate application email.
        
        Args:
            profile: User profile.
            job_info: Job information.
            matching: Profile-job matching analysis.
            feedback: Feedback from evaluator (for iterations).
            iteration: Current iteration number.
            
        Returns:
            Generated email draft.
        """
        self.logger.info(
            "Generating email",
            company=job_info.company,
            title=job_info.job_title,
            iteration=iteration
        )
        
        try:
            context = self._prepare_context(profile, job_info, matching, feedback)
            
            # Create prompt
            if feedback:
                prompt = ChatPromptTemplate.from_messages([
                    ("system", self.system_prompt),
                    ("human", "Improve email.\nCONTEXT:{context}\nFEEDBACK:{feedback}")
                ])
                result = await invoke_structured_prompt(
                    prompt, {"context": context, "feedback": feedback[:1000]},
                    EmailDraft, temperature=0.5, max_tokens=2400, agent_name="Generator"
                )
            else:
                prompt = ChatPromptTemplate.from_messages([
                    ("system", self.system_prompt),
                    ("human", "Write the application email.\nCONTEXT:{context}")
                ])
                result = await invoke_structured_prompt(
                    prompt, {"context": context},
                    EmailDraft, temperature=0.5, max_tokens=2400, agent_name="Generator"
                )
            
            draft: EmailDraft = result
            
            self.logger.info(
                "Email generated",
                subject_length=len(draft.subject),
                word_count=draft.word_count,
                iteration=iteration
            )
            
            return draft
        
        except Exception as e:
            self.logger.error(f"Generation failed: {e}", exc_info=True)
            
            raise LLMAgentError(f"Generation failed: {e}") from e
    
    def _prepare_context(
        self,
        profile: UserProfile,
        job_info: JobInfo,
        matching: MatchingResult,
        feedback: Optional[str] = None
    ) -> str:
        """Prepare context for email generation."""
        payload = {
            "profile": {
                "name": profile.full_name,
                "email": profile.email,
                "phone": profile.phone,
                "location": profile.location,
                "summary": (profile.summary or "")[:500],
                "skills": profile.technical_skills[:20],
                "experience": [
                    {
                        "role": exp.position,
                        "company": exp.company,
                        "achievements": exp.achievements[:3],
                    }
                    for exp in profile.work_experience[:2]
                ],
            },
            "job": {
                "title": job_info.job_title,
                "company": job_info.company,
                "location": job_info.location,
                "work_mode": job_info.work_mode,
                "employment_type": job_info.job_type,
                "experience": job_info.experience_required,
                "description": job_info.job_description[:800],
                "instructions": job_info.application_instructions,
                "required": job_info.required_skills[:12],
                "requirements": (job_info.requirements or [])[:12],
                "responsibilities": (job_info.responsibilities or [])[:12],
            },
            "match": {
                "matched": matching.matched_skills[:12],
                "achievements": matching.top_achievements[:4],
                "experiences": matching.relevant_experiences[:3],
                "gaps": matching.gaps_to_address[:4],
            },
            "rules": [
                "Never fabricate facts",
                "Use profile facts only",
                "Follow instructions exactly",
                "Write 150-250 words",
            ],
        }
        return compact_json(payload)


# Global instance
generator_agent = GeneratorAgent()
