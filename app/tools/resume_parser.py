"""
Resume parser tool.

Extracts text and structured information from PDF resumes using pypdf.
"""

import re
from datetime import date
from pathlib import Path
from typing import Optional

from pypdf import PdfReader

from app.schemas.profile import (
    Certification,
    Education,
    Project,
    UserProfile,
    WorkExperience,
)
from app.utils.logging import tool_logger


class ResumeParser:
    """
    Parse PDF resumes and extract structured information.
    
    Uses pypdf for text extraction and regex/heuristics for structure.
    For production use, consider integrating an LLM for better parsing.
    """
    
    def __init__(self):
        """Initialize resume parser."""
        self.logger = tool_logger
    
    def parse_pdf(self, file_path: str | Path) -> str:
        """
        Extract text from PDF file.
        
        Args:
            file_path: Path to PDF file.
            
        Returns:
            Extracted text content.
            
        Raises:
            ValueError: If file is not readable or not a PDF.
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise ValueError(f"File not found: {file_path}")
        
        if file_path.suffix.lower() != ".pdf":
            raise ValueError(f"File must be a PDF: {file_path}")
        
        try:
            reader = PdfReader(str(file_path))
            
            # Extract text from all pages
            text_parts = []
            for page in reader.pages:
                text_parts.append(page.extract_text())
            
            full_text = "\n".join(text_parts)
            
            self.logger.info(
                f"Extracted {len(full_text)} characters from {len(reader.pages)} pages",
                file=file_path.name
            )
            
            return full_text
        
        except Exception as e:
            self.logger.error(f"Failed to parse PDF: {e}", file=file_path.name)
            raise ValueError(f"Failed to parse PDF: {e}")
    
    def parse_to_profile(
        self,
        file_path: str | Path,
        default_email: Optional[str] = None
    ) -> UserProfile:
        """
        Parse PDF resume into structured UserProfile.
        
        This is a basic implementation using regex and heuristics.
        For production, consider using an LLM to parse resumes with
        with_structured_output for better accuracy.
        
        Args:
            file_path: Path to PDF resume.
            default_email: Default email if not found in resume.
            
        Returns:
            Structured UserProfile.
        """
        text = self.parse_pdf(file_path)
        
        # Extract basic information
        name = self._extract_name(text)
        email = self._extract_email(text) or default_email or "user@example.com"
        phone = self._extract_phone(text)
        location = self._extract_location(text)
        
        # Extract URLs
        linkedin = self._extract_linkedin(text)
        github = self._extract_github(text)
        portfolio = self._extract_portfolio(text)
        
        # Extract sections
        summary = self._extract_summary(text)
        technical_skills = self._extract_skills(text, "technical")
        soft_skills = self._extract_skills(text, "soft")
        
        # Create profile
        profile = UserProfile(
            full_name=name,
            email=email,
            phone=phone,
            location=location,
            linkedin_url=linkedin,
            github_url=github,
            portfolio_url=portfolio,
            summary=summary,
            technical_skills=technical_skills,
            soft_skills=soft_skills,
            resume_file_path=str(file_path),
            parsed_at=date.today(),
        )
        
        self.logger.info(
            f"Parsed resume for {name}",
            skills_count=len(technical_skills),
            file=Path(file_path).name
        )
        
        return profile
    
    def _extract_name(self, text: str) -> str:
        """Extract name from resume (usually first line)."""
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        
        # First non-empty line is usually the name
        if lines:
            # Clean up common resume header elements
            first_line = lines[0]
            # Remove common titles
            first_line = re.sub(
                r"^(Resume|CV|Curriculum Vitae)\s*[-:]?\s*",
                "",
                first_line,
                flags=re.IGNORECASE
            )
            if first_line and len(first_line) < 50:  # Names are usually short
                return first_line.strip()
        
        return "Unknown"
    
    def _extract_email(self, text: str) -> Optional[str]:
        """Extract email address from resume."""
        # Email regex pattern
        email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        matches = re.findall(email_pattern, text)
        
        if matches:
            # Prefer non-generic emails
            for email in matches:
                if not any(x in email.lower() for x in ["example", "domain", "email"]):
                    return email.lower()
            return matches[0].lower()
        
        return None
    
    def _extract_phone(self, text: str) -> Optional[str]:
        """Extract phone number from resume."""
        # Phone pattern (US/international formats)
        phone_patterns = [
            r"\+?1?\s*\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}",  # US
            r"\+\d{1,3}[\s.-]?\d{2,4}[\s.-]?\d{2,4}[\s.-]?\d{2,4}",  # International
        ]
        
        for pattern in phone_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0).strip()
        
        return None
    
    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location from resume."""
        # Look for city, state patterns in first few lines
        lines = text.split("\n")[:10]
        
        # Pattern: City, State or City, Country
        location_pattern = r"\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)*),\s*([A-Z]{2}|[A-Z][a-z]+)\b"
        
        for line in lines:
            match = re.search(location_pattern, line)
            if match:
                return match.group(0)
        
        return None
    
    def _extract_linkedin(self, text: str) -> Optional[str]:
        """Extract LinkedIn URL."""
        linkedin_pattern = r"https?://(?:www\.)?linkedin\.com/in/[\w-]+"
        match = re.search(linkedin_pattern, text, re.IGNORECASE)
        return match.group(0) if match else None
    
    def _extract_github(self, text: str) -> Optional[str]:
        """Extract GitHub URL."""
        github_pattern = r"https?://(?:www\.)?github\.com/[\w-]+"
        match = re.search(github_pattern, text, re.IGNORECASE)
        return match.group(0) if match else None
    
    def _extract_portfolio(self, text: str) -> Optional[str]:
        """Extract portfolio/personal website URL."""
        # Look for URLs that are not LinkedIn/GitHub
        url_pattern = r"https?://(?:www\.)?[\w.-]+\.[\w]{2,}"
        matches = re.findall(url_pattern, text, re.IGNORECASE)
        
        for url in matches:
            url_lower = url.lower()
            if "linkedin" not in url_lower and "github" not in url_lower:
                return url
        
        return None
    
    def _extract_summary(self, text: str) -> Optional[str]:
        """Extract professional summary or objective."""
        # Look for summary section
        summary_patterns = [
            r"(?:Professional\s+)?Summary[\s:]+(.*?)(?=\n\s*\n|\n[A-Z][A-Z\s]+:)",
            r"(?:Career\s+)?Objective[\s:]+(.*?)(?=\n\s*\n|\n[A-Z][A-Z\s]+:)",
            r"Profile[\s:]+(.*?)(?=\n\s*\n|\n[A-Z][A-Z\s]+:)",
        ]
        
        for pattern in summary_patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                summary = match.group(1).strip()
                # Limit to reasonable length
                if len(summary) < 500:
                    return summary
        
        return None
    
    def _extract_skills(self, text: str, skill_type: str = "technical") -> list[str]:
        """
        Extract skills from resume.
        
        Args:
            text: Resume text.
            skill_type: "technical" or "soft".
            
        Returns:
            List of skills.
        """
        skills = []
        
        if skill_type == "technical":
            # Common technical skills keywords
            tech_keywords = [
                "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "Go", "Rust",
                "React", "Vue", "Angular", "Node.js", "Django", "Flask", "FastAPI",
                "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis",
                "Docker", "Kubernetes", "AWS", "Azure", "GCP",
                "Git", "CI/CD", "Linux", "REST", "GraphQL", "API",
                "Machine Learning", "AI", "Data Science", "TensorFlow", "PyTorch",
                "HTML", "CSS", "Tailwind", "Bootstrap",
            ]
            
            # Find matches (case-insensitive)
            text_lower = text.lower()
            for keyword in tech_keywords:
                if keyword.lower() in text_lower:
                    skills.append(keyword)
        
        elif skill_type == "soft":
            # Common soft skills
            soft_keywords = [
                "Leadership", "Communication", "Teamwork", "Problem Solving",
                "Critical Thinking", "Project Management", "Agile", "Scrum",
                "Collaboration", "Mentoring", "Public Speaking",
            ]
            
            text_lower = text.lower()
            for keyword in soft_keywords:
                if keyword.lower() in text_lower:
                    skills.append(keyword)
        
        return skills
    
    def validate_pdf_size(self, file_path: str | Path, max_size_mb: int = 5) -> bool:
        """
        Check if PDF file size is within limit.
        
        Args:
            file_path: Path to PDF.
            max_size_mb: Maximum size in MB.
            
        Returns:
            True if within limit.
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            return False
        
        size_mb = file_path.stat().st_size / (1024 * 1024)
        return size_mb <= max_size_mb


# Global parser instance
resume_parser = ResumeParser()


def parse_resume(file_path: str | Path, default_email: Optional[str] = None) -> UserProfile:
    """
    Parse resume PDF into UserProfile.
    
    Convenience function using global parser instance.
    
    Args:
        file_path: Path to PDF resume.
        default_email: Default email if not found.
        
    Returns:
        Structured UserProfile.
    """
    return resume_parser.parse_to_profile(file_path, default_email)


def extract_resume_text(file_path: str | Path) -> str:
    """
    Extract raw text from resume PDF.
    
    Args:
        file_path: Path to PDF resume.
        
    Returns:
        Extracted text.
    """
    return resume_parser.parse_pdf(file_path)
