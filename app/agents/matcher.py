"""
Matcher Agent - Profile-job matching and achievement selection.

Analyzes user profile against job requirements to identify fit.
"""

from pathlib import Path

from langchain_core.prompts import ChatPromptTemplate

from app.schemas.email import MatchingResult
from app.schemas.job_info import JobInfo
from app.schemas.profile import UserProfile
from app.utils.llm_factory import get_llm
from app.utils.logging import agent_logger
from app.utils.prompts import escape_prompt_braces
from app.utils.structured_output import invoke_structured_prompt, LLMAgentError
from app.utils.llm_cache import matching_cache
from app.utils.prompts import compact_json
from app.services.user_settings import current_runtime_config


class MatcherAgent:
    """
    Match user profile to job requirements.
    
    Identifies skill matches, gaps, relevant experiences, and top achievements
    to highlight in the application.
    """
    
    def __init__(self):
        """Initialize matcher agent."""
        self.logger = agent_logger
        
        # Load system prompt
        self.system_prompt = self._load_prompt()
    
    def _load_prompt(self) -> str:
        """Load matcher system prompt from file."""
        prompt_path = Path(__file__).parent.parent / "prompts" / "matcher_prompt.md"
        
        try:
            with open(prompt_path, "r") as f:
                return escape_prompt_braces(f.read())
        except Exception as e:
            self.logger.warning(f"Could not load matcher prompt: {e}")
            return "You are a career advisor. Analyze how well the user's profile matches the job requirements."
    
    async def match(
        self,
        profile: UserProfile,
        job_info: JobInfo
    ) -> MatchingResult:
        """
        Analyze profile-job fit.
        
        Args:
            profile: User profile with experience, skills, achievements.
            job_info: Job posting information.
            
        Returns:
            Matching analysis with skills, experiences, and recommendations.
        """
        self.logger.info(
            "Matching profile to job",
            user=profile.full_name,
            company=job_info.company,
            title=job_info.job_title
        )
        
        try:
            profile_payload = {
                "name": profile.full_name,
                "location": profile.location,
                "summary": profile.summary,
                "skills": profile.technical_skills,
                "soft_skills": profile.soft_skills,
                "experience": [
                    {"role": exp.position, "company": exp.company,
                     "achievements": exp.achievements[:3], "technologies": exp.technologies[:8]}
                    for exp in profile.work_experience[:3]
                ],
                "education": [
                    {"degree": edu.degree, "institution": edu.institution}
                    for edu in profile.education[:2]
                ],
                "projects": [
                    {"name": proj.name, "description": proj.description[:180],
                     "technologies": proj.technologies[:8]}
                    for proj in profile.projects[:3]
                ],
            }
            job_payload = {
                "title": job_info.job_title,
                "company": job_info.company,
                "location": job_info.location,
                "work_mode": job_info.work_mode,
                "employment_type": job_info.job_type,
                "required": job_info.required_skills[:12],
                "preferred": job_info.preferred_skills[:8],
                "requirements": (job_info.requirements or [])[:12],
                "responsibilities": (job_info.responsibilities or [])[:12],
                "experience": job_info.experience_required,
                "instructions": job_info.application_instructions,
                "description": job_info.job_description[:900],
            }
            runtime = current_runtime_config()
            cache_key = matching_cache.key(
                compact_json(profile_payload)
                + "|"
                + compact_json(job_payload)
                + f"|user={runtime.user_id}|provider={runtime.provider}"
                + f"|model={runtime.model_name}|temperature={runtime.temperature}"
            )
            cached = matching_cache.get(cache_key)
            if cached is not None:
                self.logger.info("Using cached profile-job match")
                return cached
            
            # Create prompt
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_prompt),
                ("human", "Match profile to job.\nPROFILE:{profile}\nJOB:{job}")
            ])
            result = await invoke_structured_prompt(
                prompt,
                {"profile": compact_json(profile_payload), "job": compact_json(job_payload)},
                MatchingResult,
                temperature=0.1,
                max_tokens=1500,
                agent_name="Matcher",
            )
            matching_cache.set(cache_key, result)
            
            self.logger.info(
                "Match analysis complete",
                match_score=result.match_score,
                recommendation=result.recommendation,
                matched_skills=len(result.matched_skills),
                missing_skills=len(result.missing_skills)
            )
            
            return result
        
        except Exception as e:
            self.logger.error(f"Matching failed: {e}", exc_info=True)
            
            raise LLMAgentError(f"Matching failed: {e}") from e
    
    def _summarize_profile(self, profile: UserProfile) -> str:
        """Create profile summary for matching."""
        parts = []
        
        # Basic info
        parts.append(f"Name: {profile.full_name}")
        parts.append(f"Email: {profile.email}")
        
        if profile.location:
            parts.append(f"Location: {profile.location}")
        
        # Summary
        if profile.summary:
            parts.append(f"\nSummary:\n{profile.summary}")
        
        # Skills
        if profile.technical_skills:
            parts.append(f"\nTechnical Skills: {', '.join(profile.technical_skills)}")
        
        if profile.soft_skills:
            parts.append(f"Soft Skills: {', '.join(profile.soft_skills)}")
        
        # Work experience
        if profile.work_experience:
            parts.append("\nWork Experience:")
            for exp in profile.get_recent_positions(5):
                parts.append(f"\n- {exp.position} at {exp.company}")
                if exp.start_date:
                    end = "Present" if exp.is_current else str(exp.end_date)
                    parts.append(f"  {exp.start_date} to {end}")
                if exp.description:
                    parts.append(f"  {exp.description}")
                if exp.achievements:
                    parts.append("  Achievements:")
                    for ach in exp.achievements:
                        parts.append(f"    • {ach}")
                if exp.technologies:
                    parts.append(f"  Technologies: {', '.join(exp.technologies)}")
        
        # Education
        if profile.education:
            parts.append("\nEducation:")
            for edu in profile.education:
                parts.append(f"- {edu.degree} from {edu.institution}")
        
        # Projects
        if profile.projects:
            parts.append("\nProjects:")
            for proj in profile.projects[:3]:  # Top 3 projects
                parts.append(f"- {proj.name}: {proj.description}")
                if proj.technologies:
                    parts.append(f"  Technologies: {', '.join(proj.technologies)}")
        
        # Certifications
        if profile.certifications:
            parts.append("\nCertifications:")
            for cert in profile.certifications:
                parts.append(f"- {cert.name} from {cert.issuing_organization}")
        
        return "\n".join(parts)
    
    def _summarize_job(self, job_info: JobInfo) -> str:
        """Create job summary for matching."""
        parts = []
        
        parts.append(f"Job Title: {job_info.job_title}")
        parts.append(f"Company: {job_info.company}")
        
        if job_info.location:
            parts.append(f"Location: {job_info.location}")
        
        if job_info.job_type:
            parts.append(f"Type: {job_info.job_type}")
        
        parts.append(f"\nDescription:\n{job_info.job_description}")
        
        if job_info.required_skills:
            parts.append(f"\nRequired Skills: {', '.join(job_info.required_skills)}")
        
        if job_info.preferred_skills:
            parts.append(f"Preferred Skills: {', '.join(job_info.preferred_skills)}")
        
        if job_info.experience_required:
            parts.append(f"\nExperience Required: {job_info.experience_required}")
        
        if job_info.education_required:
            parts.append(f"Education Required: {job_info.education_required}")
        
        if job_info.application_instructions:
            parts.append(f"\nApplication Instructions: {job_info.application_instructions}")
        
        return "\n".join(parts)


# Global instance
matcher_agent = MatcherAgent()
