"""Sends prompts to the LLMPing Docker server and summarizes READMEs in JSON batches."""

import argparse
import asyncio
import json

import httpx
from config import settings


async def call_llmping(prompt: str, provider: str = None, model: str = None) -> str:
    """POST a prompt to LLMPing /ping and return the first successful response."""
    try:
        body = {"prompt": prompt}
        if provider:
            body["provider"] = provider
        if model:
            body["model"] = model
        async with httpx.AsyncClient(timeout=60.0) as client:
            r = await client.post(f"{settings.LLMPING_URL}/ping", json=body)
            r.raise_for_status()
            data = r.json()
            for result in data.get("results", []):
                if result.get("ok") and result.get("status") == "OK":
                    return result.get("text", "")
            return data.get("results", [{}])[0].get("text", "")
    except Exception:
        return ""


async def summarize_readme_text(repo_name: str, readme: str) -> str:
    """Ask the LLM to summarize a README in ~500 words."""
    if not readme:
        return "No README to summarize."
    prompt = f"""Summarize the following project README in about 500 words. Cover: what the project does, tech stack, setup, and key features.

Project: {repo_name}
README:
{readme}"""
    return await call_llmping(prompt, settings.LLM_PROVIDER, settings.MODEL_NAME)


async def process_json(input_path: str) -> dict:
    """Read a JSON file, summarize each README, return updated data with logs."""
    try:
        with open(input_path) as f:
            data = json.load(f)
    except Exception:
        return {"logs": ["Failed to read input file"], "repos": []}
    repos = data.get("repos", [])
    logs = data.get("logs", [])
    for repo in repos:
        if repo.get("isSummarised"):
            continue
        if repo.get("readme"):
            summary = await summarize_readme_text(repo["name"], repo["readme"])
            repo["summary"] = summary
            repo["isSummarised"] = True
            logs.append(f"Summarized {repo['name']}")
        else:
            repo["summary"] = "No README to summarize."
            repo["isSummarised"] = True
    return {"logs": logs, "repos": repos}


def run(input_path: str, output_path: str | None = None):
    """Sync entry point: read JSON, summarize all READMEs, write back."""
    out = output_path or input_path
    data = asyncio.run(process_json(input_path))
    with open(out, "w") as f:
        json.dump(data, f, indent=2)
    n = sum(1 for r in data["repos"] if r.get("summary"))
    print(f"Summarized {n} repos. Saved to {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LLMfeed - summarize READMEs in a JSON file")
    parser.add_argument("input", help="Input JSON file")
    parser.add_argument("--output", help="Output JSON file (default: overwrites input)")
    args = parser.parse_args()
    run(args.input, args.output)
