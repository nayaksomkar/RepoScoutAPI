"""CLI server: fetch, summarize, query, or serve FastAPI — one mode at a time."""

import argparse
import asyncio
import json
import sys

from github_fetcher import get_user_repos, get_readme
from LLMfeed import summarize_readme_text, run as llmfeed_run
from LLMQuery import ask_question, interactive as query_interactive


async def mode_fetch(args):
    """Fetch repos + READMEs from GitHub, optionally summarize, save JSON."""
    repos = await get_user_repos(args.username)
    print(f"Total repos: {len(repos)}")

    to_fetch = repos[:args.numofrepo] if args.numofrepo > 0 else repos
    if args.projects:
        lower = {p.lower() for p in args.projects}
        to_fetch = [r for r in to_fetch if r["name"].lower() in lower]

    results = []
    total = len(to_fetch)
    for i, repo in enumerate(to_fetch, start=1):
        readme = await get_readme(repo["full_name"])
        entry = {
            "index": i,
            "name": repo["name"],
            "readme": readme or "",
            "readme_found": readme is not None,
        }
        if args.summarize and readme:
            summary = await summarize_readme_text(repo["name"], readme)
            entry["summary"] = summary
            entry["isSummarised"] = True
            print(f"  [{i}/{total}] {repo['name']} [ok, summarized]")
        else:
            status = "ok" if readme else "NOT FOUND"
            print(f"  [{i}/{total}] {repo['name']} [{status}]")
        results.append(entry)

    output = args.output or f"{args.username}_readmes.json"
    with open(output, "w") as f:
        json.dump({"logs": [], "repos": results}, f, indent=2)
    print(f"Saved {len(results)} repos to {output}")


def mode_summarize(args):
    """Summarize READMEs in an existing JSON file."""
    llmfeed_run(args.input, args.output)


async def mode_query(args):
    """Ask a single question against the readmes JSON."""
    answer = await ask_question(args.question, args.input)
    print(answer)


def mode_query_interactive(args):
    """Interactive Q&A session against the readmes JSON."""
    asyncio.run(query_interactive(args.input))


def mode_serve(args):
    """Start the FastAPI server (main:app)."""
    import uvicorn
    uvicorn.run("main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RepoScoutAPI - CLI Server")
    sub = parser.add_subparsers(dest="mode", required=True)

    fetch = sub.add_parser("fetch", help="Fetch repos and READMEs from GitHub")
    fetch.add_argument("username", help="GitHub username")
    fetch.add_argument("--numofrepo", type=int, default=0, help="Number of repos (0 = all)")
    fetch.add_argument("--projects", nargs="+", default=[], help="Filter by project name")
    fetch.add_argument("--summarize", action="store_true", help="Summarize each README")
    fetch.add_argument("--output", help="Output JSON path")

    summ = sub.add_parser("summarize", help="Summarize READMEs in an existing JSON file")
    summ.add_argument("input", help="Input JSON file")
    summ.add_argument("--output", help="Output JSON file (default: overwrites input)")

    query = sub.add_parser("query", help="Ask a single question about the repos")
    query.add_argument("input", help="Input JSON file")
    query.add_argument("--question", "-q", required=True, help="Question to ask")

    qinter = sub.add_parser("query-interactive", help="Interactive Q&A about the repos")
    qinter.add_argument("input", help="Input JSON file")

    serve = sub.add_parser("serve", help="Start the FastAPI server")
    serve.add_argument("--host", default="0.0.0.0", help="Host (default: 0.0.0.0)")
    serve.add_argument("--port", type=int, default=8000, help="Port (default: 8000)")
    serve.add_argument("--reload", action="store_true", help="Enable auto-reload")

    args = parser.parse_args()

    try:
        if args.mode == "fetch":
            asyncio.run(mode_fetch(args))
        elif args.mode == "summarize":
            mode_summarize(args)
        elif args.mode == "query":
            asyncio.run(mode_query(args))
        elif args.mode == "query-interactive":
            mode_query_interactive(args)
        elif args.mode == "serve":
            mode_serve(args)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
