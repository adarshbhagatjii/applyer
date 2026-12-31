"""
Extractor Agent - Job information extraction from text or images.

Uses LLM with structured output to extract job posting details.
"""

from pathlib import Path
from typing import Optional

from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from app.schemas.job_info import ExtractionResult, JobInfo, JobInfoFallback
from app.services.user_settings import current_runtime_config
from app.tools.email_validator import extract_emails_from_text
from app.utils.llm_factory import get_llm
from app.utils.logging import agent_logger
from app.utils.prompts import escape_prompt_braces
from app.utils.structured_output import invoke_structured_prompt, invoke_structured_messages
from app.utils.llm_cache import extraction_cache
from app.utils.rapid_ocr import extract_text as extract_text_with_rapid_ocr


class ExtractorAgent:
    """
    Extract structured job information from text or images.
    
    Uses vision LLM for images, text LLM for text input.
    Falls back to regex email extraction if LLM extraction fails.
    """
    
    def __init__(self):
        """Initialize extractor agent."""
        self.logger = agent_logger
        
        # Load system prompt
        self.system_prompt = self._load_prompt()
    
    def _load_prompt(self) -> str:
        """Load extractor system prompt from file."""
        prompt_path = Path(__file__).parent.parent / "prompts" / "extractor_prompt.md"
        
        try:
            with open(prompt_path, "r") as f:
                prompt = f.read()
            # ChatPromptTemplate interprets single braces as variables. The
            # extractor prompt contains JSON examples, so escape all braces so
            # only the explicit {text} human-input variable is parsed.
            return escape_prompt_braces(prompt)
        except Exception as e:
            self.logger.warning(f"Could not load extractor prompt: {e}")
            return "You are a job posting information extractor. Extract structured information from the job posting."
    
    async def extract_from_text(self, text: str) -> ExtractionResult:
        """
        Extract job information from plain text.
        
        Args:
            text: Job posting text.
            
        Returns:
            Extraction result with JobInfo or fallback.
        """
        self.logger.info("Extracting job info from text", length=len(text))
        runtime = current_runtime_config()
        cache_key = extraction_cache.key(
            f"{text}|user={runtime.user_id}|provider={runtime.provider}|"
            f"model={runtime.model_name}|temperature={runtime.temperature}"
        )
        cached = extraction_cache.get(cache_key)
        if cached is not None:
            self.logger.info("Using cached job extraction")
            return cached
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_prompt),
                ("human", "Extract this job posting:\n{text}")
            ])
            job_info = await invoke_structured_prompt(
                prompt,
                {"text": text},
                JobInfo,
                temperature=0.2,
                max_tokens=3072 if runtime.free_llm else 4096,
                agent_name="Extractor",
                low_usage=runtime.free_llm,
            )
            
            # Set extraction method
            job_info.extraction_method = "text"
            
            self.logger.info(
                "Successfully extracted job info",
                company=job_info.company,
                title=job_info.job_title,
                emails=len(job_info.hr_emails),
                confidence=job_info.confidence_score
            )
            
            # Validate result
            if not job_info.has_valid_contact():
                # Try regex fallback for emails
                self.logger.warning("No emails extracted by LLM, trying regex fallback")
                fallback_emails = extract_emails_from_text(text)
                
                if fallback_emails:
                    job_info.hr_emails = fallback_emails
                    self.logger.info(f"Regex fallback found {len(fallback_emails)} emails")
            
            # Check completeness
            if not job_info.is_complete():
                return ExtractionResult(
                    success=False,
                    job_info=job_info,
                    warnings=[
                        "Extraction incomplete - missing critical fields",
                        f"Missing: {', '.join(job_info.missing_fields)}"
                    ]
                )
            
            result = ExtractionResult(success=True, job_info=job_info)
            extraction_cache.set(cache_key, result)
            return result
        
        except Exception as e:
            self.logger.error(f"Text extraction failed: {e}", exc_info=True)
            
            # Fallback to regex email extraction
            fallback_emails = extract_emails_from_text(text)
            
            return ExtractionResult(
                success=False,
                fallback=JobInfoFallback(
                    raw_text=text,
                    extracted_emails=fallback_emails,
                    partial_info=None,
                    error_message=str(e),
                    needs_user_input=True
                ),
                errors=[f"LLM extraction failed: {str(e)}"]
            )
    
    async def extract_from_image(
        self,
        image_data: bytes,
        image_format: str = "png"
    ) -> ExtractionResult:
        """
        Extract job information from image (screenshot).
        
        Uses vision LLM with OCR capabilities.
        
        Args:
            image_data: Image bytes.
            image_format: Image format (png, jpg, jpeg, webp).
            
        Returns:
            Extraction result with JobInfo or fallback.
        """
        self.logger.info(
            "Extracting job info from image",
            size=len(image_data),
            format=image_format
        )
        
        recognized_text = ""
        runtime = current_runtime_config()
        try:
            if runtime.rapid_ocr:
                recognized_text = await extract_text_with_rapid_ocr(image_data)
                self.logger.info(
                    "RapidOCR completed",
                    characters=len(recognized_text),
                    lines=len(recognized_text.splitlines()),
                )
                result = await self.extract_from_text(recognized_text)
                if result.job_info:
                    result.job_info.extraction_method = "ocr"
                return result

            # Encode image to base64
            import base64
            image_b64 = base64.b64encode(image_data).decode("utf-8")
            mime_subtype = image_format.strip().lower()
            if mime_subtype in {"jpg", "jpeg"}:
                mime_subtype = "jpeg"
            
            # Create message with image
            message = HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": self.system_prompt + "\n\nExtract job information from this image:"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/{mime_subtype};base64,{image_b64}"
                        }
                    }
                ]
            )
            
            # Extract
            job_info = await invoke_structured_messages(
                [message],
                JobInfo,
                temperature=0.2,
                max_tokens=3072 if runtime.free_llm else 1200,
                agent_name="VisionExtractor",
                model_type="vision",
                low_usage=runtime.free_llm,
            )
            
            # Set extraction method
            job_info.extraction_method = "vision"
            
            self.logger.info(
                "Successfully extracted job info from image",
                company=job_info.company,
                title=job_info.job_title,
                emails=len(job_info.hr_emails),
                confidence=job_info.confidence_score
            )
            
            # Check completeness
            if not job_info.is_complete():
                return ExtractionResult(
                    success=False,
                    job_info=job_info,
                    warnings=[
                        "Extraction incomplete - missing critical fields",
                        f"Missing: {', '.join(job_info.missing_fields)}"
                    ]
                )
            
            return ExtractionResult(success=True, job_info=job_info)
        
        except Exception as e:
            method = "RapidOCR" if runtime.rapid_ocr else "Vision"
            self.logger.error(f"{method} image extraction failed: {e}", exc_info=True)
            
            return ExtractionResult(
                success=False,
                fallback=JobInfoFallback(
                    raw_text=recognized_text,
                    extracted_emails=extract_emails_from_text(recognized_text),
                    partial_info=None,
                    error_message=f"{method} extraction failed: {str(e)}",
                    needs_user_input=True
                ),
                errors=[f"{method} extraction failed: {str(e)}"]
            )
    
    async def extract(
        self,
        text: Optional[str] = None,
        image_data: Optional[bytes] = None,
        image_format: str = "png"
    ) -> ExtractionResult:
        """
        Extract job information from text or image.
        
        Args:
            text: Job posting text (if text input).
            image_data: Image bytes (if image input).
            image_format: Image format.
            
        Returns:
            Extraction result.
        """
        if text:
            return await self.extract_from_text(text)
        elif image_data:
            return await self.extract_from_image(image_data, image_format)
        else:
            return ExtractionResult(
                success=False,
                errors=["No input provided - need either text or image"]
            )


# Global instance
extractor_agent = ExtractorAgent()
