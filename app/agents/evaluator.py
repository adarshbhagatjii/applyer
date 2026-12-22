"""
Evaluator Agent - LLM-as-judge email scoring.

Scores emails across multiple dimensions and provides pass/fail verdict.
"""

from pathlib import Path

from langchain_core.prompts import ChatPromptTemplate

from app.config import settings
from app.schemas.email import EmailDraft
from app.schemas.evaluation import EmailEvaluation
from app.schemas.job_info import JobInfo
from app.schemas.profile import UserProfile
from app.utils.llm_factory import get_llm, get_model_name
from app.utils.logging import agent_logger
from app.utils.prompts import escape_prompt_braces
from app.utils.structured_output import invoke_structured_prompt, LLMAgentError
from app.utils.prompts import compact_json


class EvaluatorAgent:
    """
    Evaluate email drafts as LLM-as-judge.
    
    Scores across 6 dimensions and provides overall verdict on quality.
    """
    
    def __init__(self):
        """Initialize evaluator agent."""
        self.logger = agent_logger
        
        # Load system prompt
        self.system_prompt = self._load_prompt()
    
    def _load_prompt(self) -> str:
        """Load evaluator system prompt from file."""
        prompt_path = Path(__file__).parent.parent / "prompts" / "evaluator_prompt.md"
        
        try:
            with open(prompt_path, "r") as f:
                return escape_prompt_braces(f.read())
        except Exception as e:
            self.logger.warning(f"Could not load evaluator prompt: {e}")
            return "You are an email evaluator. Score the email draft across multiple dimensions."
    
    async def evaluate(
        self,
        draft: EmailDraft,
        profile: UserProfile,
        job_info: JobInfo,
        threshold: float = settings.min_evaluation_score
    ) -> EmailEvaluation:
        """
        Evaluate email draft.
        
        Args:
            draft: Email draft to evaluate.
            profile: User profile (for accuracy checking).
            job_info: Job information (for relevance and compliance).
            threshold: Minimum score for pass (default from settings).
            
        Returns:
            Complete evaluation with scores and verdict.
        """
        self.logger.info(
            "Evaluating email draft",
            company=job_info.company,
            threshold=threshold
        )
        
        try:
            context = self._prepare_context(draft, profile, job_info, threshold)
            
            # Create prompt
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_prompt),
                ("human", "Evaluate the draft.\nCONTEXT:{context}")
            ])
            result = await invoke_structured_prompt(
                prompt, {"context": context},
                EmailEvaluation, temperature=0.1, max_tokens=2400, agent_name="Evaluator"
            )
            
            # Set metadata
            result.evaluation_model = get_model_name("text")
            result.threshold_used = threshold
            
            # Recalculate overall score with weighted average
            result.overall_score = result.calculate_overall_score()
            
            # Determine pass/fail
            result.pass_threshold = (
                result.overall_score >= threshold
                and not result.has_blocking_issues()
            )
            
            self.logger.info(
                "Evaluation complete",
                overall_score=result.overall_score,
                verdict=result.verdict,
                passed=result.pass_threshold,
                critical_issues=len(result.critical_issues)
            )
            
            return result
        
        except Exception as e:
            self.logger.error(f"Evaluation failed: {e}", exc_info=True)
            
            raise LLMAgentError(f"Evaluation failed: {e}") from e
    
    def _prepare_context(
        self,
        draft: EmailDraft,
        profile: UserProfile,
        job_info: JobInfo,
        threshold: float
    ) -> str:
        """Prepare context for evaluation."""
        payload = {
            "draft": {"subject": draft.subject, "body": draft.body[:3000]},
            "profile": {
                "experience_years": profile.get_total_experience_years(),
                "skills": profile.technical_skills[:20],
                "experience": [
                    {
                        "role": exp.position,
                        "company": exp.company,
                        "achievements": exp.achievements[:2],
                    }
                    for exp in profile.work_experience[:3]
                ],
                "certifications": [cert.name for cert in profile.certifications[:5]],
            },
            "job": {
                "title": job_info.job_title,
                "company": job_info.company,
                "required": job_info.required_skills[:12],
                "instructions": job_info.application_instructions,
                "job_code": job_info.job_code,
            },
            "threshold": threshold,
            "rules": [
                "Score relevance, personalization, accuracy, tone, clarity, instruction_compliance 1-10",
                "Accuracy and instruction compliance are weighted 1.5x",
                "Mark critical issues for fabrication or missed critical instructions",
                "should_iterate true only when below threshold or critical issues",
            ],
        }
        return compact_json(payload)


# Global instance
evaluator_agent = EvaluatorAgent()
