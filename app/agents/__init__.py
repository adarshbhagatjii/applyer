"""
Agents package.

Multi-agent system for job application workflow.
Each agent has a specific responsibility in the pipeline.
"""

from .corrector import corrector_agent, CorrectorAgent
from .evaluator import evaluator_agent, EvaluatorAgent
from .extractor import extractor_agent, ExtractorAgent
from .generator import generator_agent, GeneratorAgent
from .matcher import matcher_agent, MatcherAgent

__all__ = [
    # Extractor
    "ExtractorAgent",
    "extractor_agent",
    # Matcher
    "MatcherAgent",
    "matcher_agent",
    # Generator
    "GeneratorAgent",
    "generator_agent",
    # Corrector
    "CorrectorAgent",
    "corrector_agent",
    # Evaluator
    "EvaluatorAgent",
    "evaluator_agent",
]
