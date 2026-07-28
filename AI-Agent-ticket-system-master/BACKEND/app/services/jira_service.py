"""Jira service for creating and managing tickets."""

from jira import JIRA, JIRAError
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()

# Map our internal priority names to Jira priority names
PRIORITY_MAP = {
    "low": "Low",
    "medium": "Medium",
    "high": "High",
    "critical": "Highest",
}

# Map Jira status names to our internal status values
STATUS_MAP = {
    # Common Jira workflow statuses
    "to do": "pending",
    "open": "pending",
    "in progress": "pending",
    "in review": "pending",
    "done": "approved",
    "closed": "approved",
    "resolved": "approved",
    "won't do": "rejected",
    "wont do": "rejected",
    "cancelled": "rejected",
    "rejected": "rejected",
    "declined": "rejected",
}


class JiraService:
    """Service for interacting with Jira API."""

    def __init__(self):
        """Initialize the Jira client from environment variables."""
        self.server = os.getenv("JIRA_SERVER")
        self.email = os.getenv("JIRA_EMAIL")
        self.api_token = os.getenv("JIRA_API_TOKEN")
        self.project_key = os.getenv("JIRA_PROJECT_KEY")

        if not all([self.server, self.email, self.api_token, self.project_key]):
            raise ValueError(
                "Missing Jira configuration. Ensure JIRA_SERVER, JIRA_EMAIL, "
                "JIRA_API_TOKEN, and JIRA_PROJECT_KEY are set in environment."
            )

        self.client = JIRA(
            server=self.server,
            basic_auth=(self.email, self.api_token),
        )

    def create_ticket(
        self,
        title: str,
        description: str,
        priority: str = "medium",
        category: Optional[str] = None,
    ) -> dict:
        """
        Create a Jira ticket and return its details.

        Args:
            title:       Short summary for the issue
            description: Full description of the issue
            priority:    Internal priority string (low/medium/high/critical)
            category:    Optional label to tag the issue with

        Returns:
            dict with keys: jira_ticket_id, title, description, priority, category, status
        """
        jira_priority = PRIORITY_MAP.get(priority.lower(), "Medium")

        issue_dict: dict = {
            "project": {"key": self.project_key},
            "summary": title,
            "description": description,
            "issuetype": {"name": "Task"},
            "priority": {"name": jira_priority},
        }

        if category:
            issue_dict["labels"] = [category.replace(" ", "_")]

        try:
            issue = self.client.create_issue(fields=issue_dict)
        except JIRAError as exc:
            raise RuntimeError(f"Failed to create Jira ticket: {exc.text}") from exc

        return {
            "jira_ticket_id": issue.key,
            "title": title,
            "description": description,
            "priority": priority.lower(),
            "category": category,
            "status": "pending",
        }

    def get_ticket_status(self, jira_ticket_id: str) -> str:
        """
        Fetch the current status of a Jira ticket.

        Args:
            jira_ticket_id: The Jira issue key (e.g. "PROJ-42")

        Returns:
            Internal status string: "pending", "approved", or "rejected"
        """
        try:
            issue = self.client.issue(jira_ticket_id)
        except JIRAError as exc:
            raise RuntimeError(
                f"Failed to fetch Jira ticket {jira_ticket_id}: {exc.text}"
            ) from exc

        raw_status: str = issue.fields.status.name.lower().strip()
        return STATUS_MAP.get(raw_status, "pending")

    def get_ticket_details(self, jira_ticket_id: str) -> dict:
        """
        Fetch full details of a Jira ticket.

        Args:
            jira_ticket_id: The Jira issue key

        Returns:
            dict with ticket fields
        """
        try:
            issue = self.client.issue(jira_ticket_id)
        except JIRAError as exc:
            raise RuntimeError(
                f"Failed to fetch Jira ticket {jira_ticket_id}: {exc.text}"
            ) from exc

        raw_status: str = issue.fields.status.name.lower().strip()

        return {
            "jira_ticket_id": issue.key,
            "title": issue.fields.summary,
            "description": issue.fields.description or "",
            "status": STATUS_MAP.get(raw_status, "pending"),
            "jira_status": issue.fields.status.name,
            "priority": (issue.fields.priority.name if issue.fields.priority else "Medium"),
        }


# Singleton instance – created lazily so missing env vars don't crash import
_jira_service: Optional[JiraService] = None


def get_jira_service() -> JiraService:
    """Return the shared JiraService instance, creating it on first call."""
    global _jira_service
    if _jira_service is None:
        _jira_service = JiraService()
    return _jira_service
