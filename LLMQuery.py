"""RAG query engine: reads readmes JSON and answers questions via LLM."""

import argparse
import asyncio
import json

from LLMfeed import call_llmping
from config import settings


def build_context(json_path: str) -> str:
    """Build RAG context string from repo readmes/summaries JSON."""
    with open(json_path) as f:
        data = json.load(f)
    repos = data.get("repos", [])
    if not repos:
        return "No repository data available."

    chunks = []
    for r in repos:
        name = r.get("name", "unknown")
        readme = r.get("readme", "")
        summary = r.get("summary", "")
        chunk = f"---\nRepo: {name}\n"
        if summary:
            chunk += f"Summary: {summary}\n"
        if readme:
            chunk += f"README (truncated): {readme[:2000]}\n"
        chunks.append(chunk)
    return "\n".join(chunks)


async def ask_question(question: str, json_path: str) -> str:
    """Ask a single question against the readmes RAG context."""
    context = build_context(json_path)
    prompt = f"""You are a GitHub profile analyst. Answer the question based solely on the repository data below.

Repository Data:
{context}

Question: {question}

Answer concisely and accurately based only on the provided data."""
    return await call_llmping(prompt, settings.LLM_PROVIDER, settings.MODEL_NAME)


async def interactive(json_path: str):
    """Interactive Q&A loop against the readmes JSON."""
    print(f"Loaded data from {json_path}. Type 'quit' to exit.\n")
    while True:
        try:
            q = input("> ")
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in ("quit", "exit", "q"):
            break
        if not q.strip():
            continue
        answer = await ask_question(q, json_path)
        print(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LLMQuery - ask questions about repo readmes")
    parser.add_argument("json_path", help="Path to the readmes JSON file")
    parser.add_argument("--question", "-q", help="Single question (omit for interactive mode)")
    args = parser.parse_args()

    if args.question:
        print(asyncio.run(ask_question(args.question, args.json_path)))
    else:
        asyncio.run(interactive(args.json_path))
