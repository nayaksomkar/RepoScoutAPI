"""LangGraph workflow: profile -> repos -> readmes -> summaries -> overall (used by POST /analyze)."""

from typing import Any, Dict, List, TypedDict

from github_fetcher import get_user_profile, get_user_repos, get_readme
from summarizer import summarize_repo, generate_overall_summary


class AgentState(TypedDict):
    """Shared state passed through the LangGraph pipeline."""
    username: str
    profile: Dict[str, Any]
    repos: List[Dict[str, Any]]
    repo_readmes: Dict[str, str]
    repo_summaries: List[str]
    overall_summary: str


async def fetch_profile_node(state: AgentState) -> AgentState:
    """Step 1: fetch GitHub profile."""
    return {"profile": await get_user_profile(state["username"])}


async def fetch_repos_node(state: AgentState) -> AgentState:
    """Step 2: fetch all public repos."""
    return {"repos": await get_user_repos(state["username"])}


async def fetch_readmes_node(state: AgentState) -> AgentState:
    """Step 3: fetch README for every repo."""
    repo_readmes = {}
    for repo in state["repos"]:
        readme = await get_readme(repo["full_name"])
        repo_readmes[repo["full_name"]] = readme or ""
    return {"repo_readmes": repo_readmes}


async def summarize_repos_node(state: AgentState) -> AgentState:
    """Step 4: generate AI summary for each repo."""
    summaries = []
    for repo in state["repos"]:
        summary = await summarize_repo(
            repo["name"],
            repo.get("description"),
            repo.get("language"),
            repo.get("stargazers_count", 0),
            state["repo_readmes"].get(repo["full_name"], ""),
        )
        summaries.append(f"### {repo['name']}\n{summary}")
    return {"repo_summaries": summaries}


async def generate_overall_node(state: AgentState) -> AgentState:
    """Step 5: generate portfolio-level overview."""
    overall = await generate_overall_summary(
        state["profile"].get("name") or state["username"],
        state["profile"].get("bio"),
        state["repo_summaries"],
    )
    return {"overall_summary": overall}


def create_analysis_graph():
    """Build a 5-node sequential LangGraph."""
    from langgraph.graph import END, StateGraph
    workflow = StateGraph(AgentState)
    workflow.add_node("fetch_profile", fetch_profile_node)
    workflow.add_node("fetch_repos", fetch_repos_node)
    workflow.add_node("fetch_readmes", fetch_readmes_node)
    workflow.add_node("summarize_repos", summarize_repos_node)
    workflow.add_node("generate_overall", generate_overall_node)
    workflow.set_entry_point("fetch_profile")
    workflow.add_edge("fetch_profile", "fetch_repos")
    workflow.add_edge("fetch_repos", "fetch_readmes")
    workflow.add_edge("fetch_readmes", "summarize_repos")
    workflow.add_edge("summarize_repos", "generate_overall")
    workflow.add_edge("generate_overall", END)
    return workflow.compile()


async def analyze_user(username: str) -> Dict[str, Any]:
    """Run the full LangGraph pipeline and return results."""
    try:
        graph = create_analysis_graph()
        result = await graph.ainvoke({
            "username": username,
            "profile": {},
            "repos": [],
            "repo_readmes": {},
            "repo_summaries": [],
            "overall_summary": "",
        })
        return {
            "username": username,
            "profile": result["profile"],
            "repos_analyzed": len(result["repos"]),
            "repo_summaries": result["repo_summaries"],
            "overall_summary": result["overall_summary"],
        }
    except Exception:
        return {
            "username": username,
            "profile": {},
            "repos_analyzed": 0,
            "repo_summaries": [],
            "overall_summary": "Analysis failed.",
        }
