"""
Tests for Evaluator Agent routing and scoring logic.
"""

import pytest

from app.schemas.email import EmailDraft
from app.schemas.evaluation import EmailEvaluation, ScoreDimension


def test_score_dimension_creation():
    """Test ScoreDimension model creation."""
    
    dimension = ScoreDimension(
        score=8.5,
        reasoning="Good relevance to job requirements",
        suggestions=["Could mention specific project experience"]
    )
    
    assert dimension.score == 8.5
    assert len(dimension.reasoning) > 0
    assert len(dimension.suggestions) == 1


def test_evaluation_weighted_score():
    """Test weighted score calculation."""
    
    evaluation = EmailEvaluation(
        relevance=ScoreDimension(score=8.0, reasoning="Good"),
        personalization=ScoreDimension(score=7.0, reasoning="Okay"),
        accuracy=ScoreDimension(score=10.0, reasoning="Perfect"),  # Weighted 1.5x
        tone=ScoreDimension(score=8.0, reasoning="Good"),
        clarity=ScoreDimension(score=9.0, reasoning="Excellent"),
        instruction_compliance=ScoreDimension(score=10.0, reasoning="Perfect"),  # Weighted 1.5x
        overall_score=0.0,  # Will be calculated
        pass_threshold=False,
        verdict="good"
    )
    
    # Calculate weighted score
    calculated = evaluation.calculate_overall_score()
    
    # Should be weighted average
    # (8 + 7 + 10*1.5 + 8 + 9 + 10*1.5) / 7 = 8.86
    assert 8.5 <= calculated <= 9.0


def test_evaluation_blocking_issues():
    """Test critical issue detection."""
    
    # Evaluation with critical issues
    evaluation_with_issues = EmailEvaluation(
        relevance=ScoreDimension(score=5.0, reasoning="Okay"),
        personalization=ScoreDimension(score=5.0, reasoning="Okay"),
        accuracy=ScoreDimension(score=3.0, reasoning="Fabrications detected"),
        tone=ScoreDimension(score=5.0, reasoning="Okay"),
        clarity=ScoreDimension(score=5.0, reasoning="Okay"),
        instruction_compliance=ScoreDimension(score=5.0, reasoning="Okay"),
        overall_score=4.5,
        pass_threshold=False,
        verdict="reject",
        critical_issues=["Fabricated experience claim", "Missing job code in subject"]
    )
    
    assert evaluation_with_issues.has_blocking_issues() is True
    
    # Evaluation without critical issues but below threshold
    evaluation_no_issues = EmailEvaluation(
        relevance=ScoreDimension(score=7.0, reasoning="Good"),
        personalization=ScoreDimension(score=7.0, reasoning="Good"),
        accuracy=ScoreDimension(score=9.0, reasoning="Accurate"),
        tone=ScoreDimension(score=7.0, reasoning="Good"),
        clarity=ScoreDimension(score=7.0, reasoning="Good"),
        instruction_compliance=ScoreDimension(score=9.0, reasoning="Good"),
        overall_score=7.5,
        pass_threshold=False,  # Below threshold
        verdict="acceptable",
        critical_issues=[]
    )
    
    assert evaluation_no_issues.has_blocking_issues() is False


def test_evaluation_improvement_feedback():
    """Test feedback generation for iterations."""
    
    evaluation = EmailEvaluation(
        relevance=ScoreDimension(
            score=6.0,
            reasoning="Somewhat relevant",
            suggestions=["Add more specific job requirement connections"]
        ),
        personalization=ScoreDimension(
            score=5.0,
            reasoning="Generic",
            suggestions=["Research company and add specific references"]
        ),
        accuracy=ScoreDimension(score=9.0, reasoning="Accurate"),
        tone=ScoreDimension(score=7.0, reasoning="Appropriate"),
        clarity=ScoreDimension(score=7.0, reasoning="Clear"),
        instruction_compliance=ScoreDimension(
            score=4.0,
            reasoning="Missing job code",
            suggestions=["Add 'REQ-2024' to subject line"]
        ),
        overall_score=6.3,
        pass_threshold=False,
        verdict="needs_improvement",
        critical_issues=["Job code missing from subject line"],
        weaknesses=["Low personalization", "Generic opening"],
        should_iterate=True,
        iteration_priority="Add job code to subject and improve personalization"
    )
    
    feedback = evaluation.get_improvement_feedback()
    
    assert len(feedback) > 0
    assert "CRITICAL" in feedback  # Has critical issues
    assert "Job code" in feedback
    assert "PRIORITY" in feedback


def test_email_draft_word_count():
    """Test email draft word count calculation."""
    
    draft = EmailDraft(
        subject="Application for Software Engineer",
        body="This is a test email body with exactly ten words here.",
        tone="professional"
    )
    
    # Word count should be calculated automatically
    assert draft.word_count == 10
