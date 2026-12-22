"""
Evaluation and scoring schemas.

Used by the Evaluator Agent to score and assess email drafts.
"""

from typing import Optional

from pydantic import BaseModel, Field


class ScoreDimension(BaseModel):
    """
    Individual scoring dimension.
    
    Each aspect of the email is scored separately.
    """
    
    score: float = Field(
        ...,
        ge=1.0,
        le=10.0,
        description="Score from 1-10"
    )
    reasoning: str = Field(
        ...,
        description="Explanation for this score",
        min_length=10
    )
    suggestions: list[str] = Field(
        default_factory=list,
        description="Specific suggestions to improve this dimension"
    )


class EmailEvaluation(BaseModel):
    """
    Complete email evaluation from the Evaluator Agent.
    
    LLM-as-judge scoring across multiple dimensions.
    """
    
    # Scoring Dimensions
    relevance: ScoreDimension = Field(
        ...,
        description="How well the email addresses the job requirements"
    )
    personalization: ScoreDimension = Field(
        ...,
        description="Level of customization to company and role"
    )
    accuracy: ScoreDimension = Field(
        ...,
        description="Truthfulness - no fabricated claims vs. profile"
    )
    tone: ScoreDimension = Field(
        ...,
        description="Appropriateness of tone (professional, respectful)"
    )
    clarity: ScoreDimension = Field(
        ...,
        description="Clarity, conciseness, and readability"
    )
    instruction_compliance: ScoreDimension = Field(
        ...,
        description="Adherence to job posting's application instructions"
    )
    
    # Overall Assessment
    overall_score: float = Field(
        ...,
        ge=1.0,
        le=10.0,
        description="Weighted average of all dimensions"
    )
    
    pass_threshold: bool = Field(
        ...,
        description="Whether the email passes the minimum quality threshold"
    )
    
    verdict: str = Field(
        ...,
        description="Final verdict: 'excellent', 'good', 'acceptable', 'needs_improvement', 'reject'"
    )
    
    # Feedback
    strengths: list[str] = Field(
        default_factory=list,
        description="What the email does well"
    )
    weaknesses: list[str] = Field(
        default_factory=list,
        description="Areas that need improvement"
    )
    critical_issues: list[str] = Field(
        default_factory=list,
        description="Blocking issues that MUST be fixed"
    )
    
    # Iteration Guidance
    should_iterate: bool = Field(
        default=False,
        description="Whether another correction iteration is recommended"
    )
    iteration_priority: Optional[str] = Field(
        default=None,
        description="What to focus on in next iteration"
    )
    
    # Metadata
    evaluation_model: str = Field(
        default="",
        description="Model used for evaluation"
    )
    threshold_used: float = Field(
        default=8.0,
        description="Minimum score threshold for pass"
    )
    
    def calculate_overall_score(
        self,
        weights: Optional[dict[str, float]] = None
    ) -> float:
        """
        Calculate weighted average score.
        
        Args:
            weights: Custom weights for each dimension. If None, uses equal weights.
            
        Returns:
            Weighted average score (1-10).
        """
        if weights is None:
            # Equal weights
            weights = {
                "relevance": 1.0,
                "personalization": 1.0,
                "accuracy": 1.5,  # Truthfulness is critical
                "tone": 1.0,
                "clarity": 1.0,
                "instruction_compliance": 1.5,  # Following instructions is critical
            }
        
        total_weight = sum(weights.values())
        weighted_sum = (
            self.relevance.score * weights["relevance"]
            + self.personalization.score * weights["personalization"]
            + self.accuracy.score * weights["accuracy"]
            + self.tone.score * weights["tone"]
            + self.clarity.score * weights["clarity"]
            + self.instruction_compliance.score * weights["instruction_compliance"]
        )
        
        return round(weighted_sum / total_weight, 2)
    
    def has_blocking_issues(self) -> bool:
        """Check if there are critical issues preventing send."""
        return len(self.critical_issues) > 0 or not self.pass_threshold
    
    def get_improvement_feedback(self) -> str:
        """
        Generate formatted feedback for the next iteration.
        
        Returns:
            Formatted feedback string to pass to Generator.
        """
        feedback_parts = []
        
        if self.critical_issues:
            feedback_parts.append("CRITICAL ISSUES:")
            for issue in self.critical_issues:
                feedback_parts.append(f"  - {issue}")
        
        if self.weaknesses:
            feedback_parts.append("\nWEAKNESSES TO ADDRESS:")
            for weakness in self.weaknesses:
                feedback_parts.append(f"  - {weakness}")
        
        # Add dimension-specific suggestions
        for dim_name, dimension in [
            ("Relevance", self.relevance),
            ("Personalization", self.personalization),
            ("Accuracy", self.accuracy),
            ("Tone", self.tone),
            ("Clarity", self.clarity),
            ("Instruction Compliance", self.instruction_compliance),
        ]:
            if dimension.suggestions:
                feedback_parts.append(f"\n{dim_name.upper()} SUGGESTIONS:")
                for suggestion in dimension.suggestions:
                    feedback_parts.append(f"  - {suggestion}")
        
        if self.iteration_priority:
            feedback_parts.append(f"\nPRIORITY FOCUS: {self.iteration_priority}")
        
        return "\n".join(feedback_parts)


class EvaluationHistory(BaseModel):
    """
    History of evaluations across iterations.
    
    Tracks improvement over correction cycles.
    """
    
    iteration_number: int = Field(..., ge=1, description="Iteration number")
    evaluation: EmailEvaluation = Field(..., description="Evaluation for this iteration")
    draft_version: str = Field(
        ...,
        description="Hash or identifier of the draft evaluated"
    )
    
    def score_improved(self, previous: Optional["EvaluationHistory"]) -> bool:
        """
        Check if score improved from previous iteration.
        
        Args:
            previous: Previous evaluation history.
            
        Returns:
            True if overall score increased.
        """
        if previous is None:
            return True
        return self.evaluation.overall_score > previous.evaluation.overall_score
