"""
Extractor Node - Extract job information from text or image.
"""

from app.agents.extractor import extractor_agent
from app.graph.state import ApplicationState
from app.schemas.job_info import ExtractionResult, JobInfo
from app.utils.free_mode_cache import free_mode_cache
from app.utils.logging import graph_logger
from app.services.user_settings import current_runtime_config


async def extractor_node(state: ApplicationState) -> ApplicationState:
    """
    Extract job information using the Extractor Agent.
    
    Uses text or vision LLM based on input type.
    
    Args:
        state: Current application state.
        
    Returns:
        Updated state with extracted job info.
    """
    graph_logger.info("Extracting job information", input_type=state.get("input_type"))
    
    state["current_stage"] = "extracting"
    
    try:
        if state.get("skip_extraction") and state.get("extracted_job"):
            state["current_stage"] = "validating"
            state["next_stage"] = "validating"
            return state

        cached_job = None
        cache_key = state.get("free_cache_key")
        if state.get("free_llm") and cache_key:
            cached_job = await free_mode_cache.get_step(cache_key, "extracted_job")

        if cached_job is not None:
            result = ExtractionResult(
                success=True,
                job_info=JobInfo.model_validate(cached_job),
            )
            graph_logger.info("Reusing persisted free-mode extraction")
        elif state["input_type"] == "text":
            result = await extractor_agent.extract_from_text(state["raw_text"])
        else:
            result = await extractor_agent.extract_from_image(
                state["image_bytes"],
                state.get("image_format", "png")
            )
        
        # Check result
        if result.success and result.job_info:
            state["extracted_job"] = result.job_info
            state["extraction_warnings"] = result.warnings
            if state.get("free_llm") and cache_key:
                await free_mode_cache.save_step(
                    cache_key,
                    "extracted_job",
                    result.job_info.model_dump(mode="json"),
                )
            
            graph_logger.info(
                "Extraction successful",
                company=result.job_info.company,
                title=result.job_info.job_title,
                confidence=result.job_info.confidence_score
            )
            
            # Proceed to validation
            state["next_stage"] = "validating"
        
        else:
            # Extraction failed
            error_msg = "Job information extraction failed"
            
            if result.errors:
                error_msg += f": {'; '.join(result.errors)}"
            
            state["errors"].append(error_msg)
            
            # If we have fallback data, still try to proceed
            if result.fallback and result.fallback.extracted_emails:
                state["warnings"].append(
                    f"Using fallback extraction with {len(result.fallback.extracted_emails)} emails"
                )
                # Could create minimal JobInfo here, but safer to stop
            
            state["should_stop"] = True
            state["stop_reason"] = "extraction_failed"
            state["current_stage"] = "failed"
            
            graph_logger.error("Extraction failed", errors=result.errors)
    
    except Exception as e:
        graph_logger.error(f"Extractor node failed: {e}", exc_info=True)
        state["errors"].append(f"Extraction error: {str(e)}")
        state["should_stop"] = True
        state["stop_reason"] = "extraction_error"
        state["current_stage"] = "failed"
    
    return state
