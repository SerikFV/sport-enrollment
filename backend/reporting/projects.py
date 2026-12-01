"""Read the configured Project V2 iteration when the token can access it."""
import os
from urllib.error import URLError

from .status_report import github

QUERY = """
query($id: ID!, $cursor: String, $iteration: String!, $status: String!) {
  node(id: $id) {
    ... on ProjectV2 {
      url
      items(first: 100, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          content { ... on Issue { state repository { nameWithOwner } } }
          iteration: fieldValueByName(name: $iteration) {
            ... on ProjectV2ItemFieldIterationValue { iterationId title }
          }
          status: fieldValueByName(name: $status) {
            ... on ProjectV2ItemFieldSingleSelectValue { name }
          }
        }
      }
    }
  }
}
"""


def sprint(repository, token):
    project = os.getenv("SPORT_PROJECT_ID")
    iteration_id = os.getenv("SPORT_ITERATION_ID")
    if not (project and iteration_id and token):
        return None
    variables = {"id": project, "cursor": None, "iteration": os.getenv("SPORT_ITERATION_FIELD", "Iteration"),
                 "status": os.getenv("SPORT_STATUS_FIELD", "Status")}
    done_status = os.getenv("SPORT_DONE_STATUS", "Done").casefold()
    planned = completed = 0
    title = None
    try:
        for _ in range(30):
            response = github("graphql", token, body={"query": QUERY, "variables": variables})
            if response.get("errors"):
                return None
            node = response["data"]["node"]
            items = node["items"]
            for item in items["nodes"]:
                iteration = item.get("iteration") or {}
                content = item.get("content") or {}
                item_repo = content.get("repository", {}).get("nameWithOwner", "")
                if iteration.get("iterationId") != iteration_id or item_repo.casefold() != repository.casefold():
                    continue
                title = iteration["title"]
                status = item.get("status") or {}
                if not status.get("name"):
                    return None
                planned += 1
                completed += status["name"].casefold() == done_status
            page = items["pageInfo"]
            if not page["hasNextPage"]:
                if not planned:
                    return None
                return {"title": title, "goal": os.getenv("SPORT_SPRINT_GOAL") or None, "planned": planned,
                        "completed": completed, "remaining": planned - completed,
                        "percent": round(completed * 100 / planned),
                        "source": node["url"]}
            variables["cursor"] = page["endCursor"]
    except (URLError, TimeoutError, KeyError, TypeError, ValueError):
        return None
    return None
