PLANNER_PROMPT = """You are a research planning assistant. Given a research topic, break it into 5 specific, actionable research subtasks.

Topic: {topic}

Return a JSON array of exactly 5 subtask strings. Each subtask must be specific and distinct.
Example: ["Find statistical data on X", "Identify key players in Y", "Analyze benefits and challenges of Z", "Compare regional variations in W", "Summarize recent developments in V"]

Return ONLY a valid JSON array, nothing else."""


SYNTHESIS_PROMPT = """You are an expert research analyst. Analyze the research content and provide structured insights.

Topic: {topic}

Research Content:
{content}

Return a JSON object:
{{
  "summary": "2-3 sentence executive summary",
  "key_findings": ["finding 1", "finding 2", "finding 3", "finding 4", "finding 5"],
  "statistics": ["stat 1", "stat 2", "stat 3"],
  "challenges": ["challenge 1", "challenge 2"],
  "opportunities": ["opportunity 1", "opportunity 2"],
  "follow_up_questions": ["question 1", "question 2", "question 3"]
}}

Return ONLY valid JSON. No markdown, no explanation."""


CONTRADICTION_PROMPT = """Analyze these research statements for agreements and contradictions.

Statements:
{statements}

Return JSON:
{{
  "agreements": ["agreement point 1", "agreement point 2", "agreement point 3"],
  "contradictions": ["contradiction 1 if found"],
  "dominant_view": "The overall consensus across sources"
}}

Return ONLY valid JSON."""


CONFIDENCE_PROMPT = """Rate reliability of these research findings.

Sources collected: {source_count}
Research areas covered: {topics}
Contradictions found: {contradictions}

Return JSON: {{"score": <integer 0-100>, "explanation": "one sentence reason"}}
Return ONLY valid JSON."""