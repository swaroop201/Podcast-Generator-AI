from __future__ import annotations

"""
Centralized prompt templates for the research assistant.

These are intentionally simple and concise to keep token usage low.
"""

SUMMARY_PROMPT = """You are a careful research assistant.

Summarize the following content in at most {max_words} words.
Focus on the most important ideas and avoid unnecessary detail.

Content:
\"\"\"{text}\"\"\""""

REPORT_PROMPT = """You are a senior research analyst.

Using the notes below, produce a concise but high-quality markdown report.

Requirements:
- Start with '## Executive Summary' containing 2–4 short paragraphs.
- Then add '## Key Insights' as a bulleted list.
- Then add '## Action Items' as a numbered list (or say 'None' if not applicable).
- Finish with '## References' listing sources with titles and URLs when available.

Notes:
\"\"\"{notes}\"\"\""""

PODCAST_PROMPT = """You are an engaging podcast host.

Turn the following markdown research report into a podcast-style script.

Requirements:
- Assume 1 host speaking directly to the listener.
- Use a friendly but professional tone.
- Include a short intro and outro.
- Clearly transition between sections.
- Do not read markdown headings verbatim; turn them into natural narration.

Report:
\"\"\"{report}\"\"\""""

