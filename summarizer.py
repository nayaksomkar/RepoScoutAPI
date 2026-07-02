"""Prompt templates for repo and portfolio summaries — wraps LLMfeed for LangGraph."""

from config import settings
from LLMfeed import call_llmping


async def summarize_repo(repo_name: str, description: str, language: str, stars: int, readme: str) -> str:
    """Generate 3-4 bullet points about a repo: what it does, tech used, features."""
    prompt = f"""Summarize the project in 3-4 bullet points: what it does, tech used, notable features.

Repo: {repo_name}
Desc: {description or "No description"}
Lang: {language or "Unknown"}
Stars: {stars}
README:
{readme or "No README available"}"""
    return await call_llmping(prompt, settings.LLM_PROVIDER, settings.MODEL_NAME)


async def generate_overall_summary(name: str, bio: str, repo_summaries: list[str]) -> str:
    """Generate 5-7 bullet points covering a developer's main techs, domains, strengths."""
    prompt = f"""Provide a 5-7 bullet point overview of this developer's portfolio: main techs, domains, strengths.

Profile: {name}
Bio: {bio or "No bio"}

Repos:
{chr(10).join(repo_summaries)}"""
    return await call_llmping(prompt, settings.LLM_PROVIDER, settings.MODEL_NAME)
