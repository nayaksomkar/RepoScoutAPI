# FastAPI server + CLI: analyze GitHub profiles, fetch READMEs, summarize with LLM

import argparse
import asyncio
import json
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import config
from github_fetcher import get_readme, get_user_repos
from LLMfeed import summarize_readme_text
from repo_analyzer import analyze_user
from summarizer import summarize_repo

app = FastAPI(title="RepoScoutAPI", description="GitHub profile analyzer with AI summaries")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class UserRequest(BaseModel):
    username: str


class RepoSummaryRequest(BaseModel):
    repo_name: str
    description: Optional[str] = ""
    language: Optional[str] = ""
    stars: int = 0
    readme: Optional[str] = ""


@app.get("/")
def read_root():
    return {"message": "RepoScoutAPI is running", "status": "healthy"}


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "llm_provider": config.settings.LLM_PROVIDER,
        "model": config.settings.MODEL_NAME,
    }


@app.post("/analyze")
async def analyze_user_endpoint(request: UserRequest):
    """Run the full LangGraph pipeline for a GitHub user."""
    try:
        result = await analyze_user(request.username)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}") from e


@app.post("/summarize-repo")
async def summarize_single_repo(request: RepoSummaryRequest):
    """Summarize a single repo given its metadata and README."""
    try:
        summary = await summarize_repo(
            request.repo_name,
            request.description,
            request.language,
            request.stars,
            request.readme,
        )
        return {"repo_name": request.repo_name, "summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}") from e


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cli():
    parser = argparse.ArgumentParser(description="RepoScoutAPI - GitHub repo analyzer")
    parser.add_argument("username", help="GitHub username to analyze")
    parser.add_argument("--count-only", action="store_true", help="Only print the number of public repos")
    parser.add_argument("--readmes", action="store_true", help="Fetch READMEs and save to JSON")
    parser.add_argument("--numofrepo", type=int, default=0, help="Number of repos to process (0 = all)")
    parser.add_argument("--output", default="", help="Output JSON path (default: <username>_readmes.json)")
    parser.add_argument("--projects", nargs="+", default=[], help="Specific project names (case-insensitive)")
    parser.add_argument("--summarize", action="store_true", help="AI-summarize each README (~500 words)")
    args = parser.parse_args()

    try:
        repos = asyncio.run(get_user_repos(args.username))
    except Exception as e:
        print(f"Error fetching repos for '{args.username}': {e}")
        return
    count = len(repos)

    if args.readmes:
        logs = []

        if args.projects:
            lower_names = {p.lower() for p in args.projects}
            matched = [r for r in repos if r["name"].lower() in lower_names]
            for name in args.projects:
                if not any(r["name"].lower() == name.lower() for r in repos):
                    msg = f"Warning: no repo found matching '{name}'"
                    logs.append(msg)
                    print(msg)
            if not matched:
                logs.append(f"No repos matched, nothing to fetch.")
                print("\n".join(logs))
                return
            to_fetch = matched
            limit = len(to_fetch)
        else:
            to_fetch = repos
            limit = args.numofrepo if args.numofrepo > 0 else count
        output = args.output or f"{args.username}_readmes.json"

        async def fetch_all():
            results = []
            for i, repo in enumerate(to_fetch[:limit], start=1):
                try:
                    readme = await get_readme(repo["full_name"])
                except Exception:
                    readme = None
                entry = {
                    "index": i,
                    "name": repo["name"],
                    "readme": readme or "",
                    "readme_found": readme is not None,
                }
                if args.summarize:
                    try:
                        summary = await summarize_readme_text(repo["name"], readme or "")
                        entry["summary"] = summary
                        entry["isSummarised"] = True
                    except Exception as e:
                        entry["summary"] = ""
                        logs.append(f"Summary failed for {repo['name']}: {e}")
                results.append(entry)
                status = "ok" if readme else "NOT FOUND"
                summ = ", summarized" if args.summarize and entry.get("summary") else ""
                print(f"[{i}/{limit}] {repo['name']} [{status}{summ}]")
            return results

        try:
            data = asyncio.run(fetch_all())
        except Exception as e:
            logs.append(f"Error fetching READMEs: {e}")
            print(f"Error fetching READMEs: {e}")
            data = []
        output_data = {"logs": logs, "repos": data}
        try:
            with open(output, "w") as f:
                json.dump(output_data, f, indent=2)
            print(f"Saved {len(data)} READMEs to {output}")
        except Exception as e:
            print(f"Error writing JSON: {e}")
    elif args.count_only:
        print(count)
    else:
        print(f"User '{args.username}' has {count} public repos.")


if __name__ == "__main__":
    cli()
