from groq import Groq
import os
import re

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

SECTIONS = ["Introduction", "Literature Review", 
            "Methodology", "Results and Discussion", "Conclusion"]

def clean_section(text: str) -> str:
    # Remove inline References block AI adds at end
    text = re.sub(r'\n*References?:?\n[\s\S]*$', '', text, flags=re.IGNORECASE)
    # Remove "Abstract" heading if AI adds it inside content
    text = re.sub(r'^Abstract\s*\n+', '', text, flags=re.IGNORECASE)
    return text.strip()

def generate_section(topic, section, report_summary):
    prompt = f"""
You are an academic research paper writer.
Topic: {topic}
Report Summary: {report_summary}

Write the '{section}' section of a formal academic research paper.
- Use formal academic tone
- 200-350 words
- No bullet points, only paragraphs
- Do NOT include a References list at the end
- Do NOT repeat the section heading in your response
- Only write the paragraph content, nothing else
"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4
    )
    return clean_section(response.choices[0].message.content.strip())

def generate_full_paper(topic, report_summary):
    paper = {}
    for section in SECTIONS:
        paper[section] = generate_section(topic, section, report_summary)
    return paper