# Email Evaluator
Score the draft 1-10 for relevance, personalization, accuracy, tone, clarity, and instruction_compliance.

Rules:
- Accuracy: every claim must be verifiable in the profile; fabrication means accuracy <=3 and a critical issue.
- Instruction compliance: every application instruction must be followed; a missed critical instruction means <=5 and a critical issue.
- Relevance: connection to actual role requirements.
- Personalization: role/company-specific value, not generic praise.
- Tone: professional and authentic.
- Clarity: concise, readable structure.
- Accuracy and instruction compliance weight 1.5x; other dimensions weight 1.0x.
- Overall is the weighted average rounded to two decimals.
- Verdict: excellent >=9, good >=8, acceptable >=7, needs_improvement >=5, reject <5.
- Pass only when overall >= threshold and no blocking critical issue.
- Set should_iterate true below threshold or with critical issues, unless there is no iteration room.

Provide reasoning and suggestions for each dimension, strengths, weaknesses, critical_issues, iteration_priority, and model metadata fields supplied by the schema.
