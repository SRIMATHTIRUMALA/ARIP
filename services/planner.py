from utils.logger import get_logger
from utils.helpers import safe_json_loads
from utils.prompt_templates import PLANNER_PROMPT
from config import Config

logger = get_logger("planner")


def plan_research(topic: str, groq_client) -> list:
    logger.info(f"Planning research for: {topic}")
    try:
        prompt = PLANNER_PROMPT.format(topic=topic)
        response = groq_client.chat.completions.create(
            model=Config.GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=512
        )
        raw = response.choices[0].message.content.strip()
        subtasks = safe_json_loads(raw)
        if isinstance(subtasks, list) and len(subtasks) >= 2:
            logger.info(f"Planner generated {len(subtasks)} subtasks")
            return subtasks
    except Exception as e:
        logger.error(f"Planner LLM error: {e}")

    # Fallback subtasks if LLM fails
    return [
        f"Find general overview and background of {topic}",
        f"Identify key statistics and data points for {topic}",
        f"Analyze benefits, advantages, and positive outcomes of {topic}",
        f"Examine challenges, limitations, and criticisms of {topic}",
        f"Summarize recent developments and future outlook for {topic}"
    ]