"""Test runner: fetch repos, summarize READMEs, query via LLM."""

import argparse
import asyncio
import json

from github_fetcher import get_user_repos, get_readme
from LLMfeed import summarize_readme_text, run as llmfeed_run
from LLMQuery import ask_question, interactive as query_interactive


async def cmd_fetch(args):
    """Fetch repos and READMEs from GitHub, optionally summarize, save to JSON."""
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


def cmd_summarize(args):
    """Summarize READMEs in an existing JSON file."""
    llmfeed_run(args.input, args.output)


async def cmd_query(args):
    """Ask a single question against the readmes JSON file."""
    answer = await ask_question(args.question, args.input)
    print(answer)


def cmd_query_interactive(args):
    """Interactive Q&A session against the readmes JSON file."""
    asyncio.run(query_interactive(args.input))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RepoScoutAPI test runner")
    sub = parser.add_subparsers(dest="mode", required=True)

    fetch_p = sub.add_parser("fetch", help="Fetch repos and READMEs from GitHub")
    fetch_p.add_argument("username", help="GitHub username")
    fetch_p.add_argument("--numofrepo", type=int, default=0, help="Number of repos (0 = all)")
    fetch_p.add_argument("--projects", nargs="+", default=[], help="Filter by project name (case-insensitive)")
    fetch_p.add_argument("--summarize", action="store_true", help="AI-summarize each README")
    fetch_p.add_argument("--output", help="Output JSON path")

    sum_p = sub.add_parser("summarize", help="Summarize READMEs in an existing JSON file")
    sum_p.add_argument("input", help="Input JSON file")
    sum_p.add_argument("--output", help="Output JSON file (default: overwrites input)")

    query_p = sub.add_parser("query", help="Ask a question about the repos in a JSON file")
    query_p.add_argument("input", help="Input JSON file")
    query_p.add_argument("--question", "-q", required=True, help="Question to ask")

    query_i = sub.add_parser("query-interactive", help="Interactive Q&A about the repos in a JSON file")
    query_i.add_argument("input", help="Input JSON file")

    args = parser.parse_args()

    if args.mode == "fetch":
        asyncio.run(cmd_fetch(args))
    elif args.mode == "summarize":
        cmd_summarize(args)
    elif args.mode == "query":
        asyncio.run(cmd_query(args))
    elif args.mode == "query-interactive":
        cmd_query_interactive(args)
