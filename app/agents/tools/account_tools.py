"""
Account tools — used by AccountAgent.

These tools query the DB for user-specific data.
Mock data is acceptable for the take-home; the integration matters.

TODO for candidate: implement these tools.
"""
from dataclasses import dataclass
from datetime import datetime


@dataclass
class BuildSummary:
    build_id: str
    pipeline: str
    status: str  # passed | failed | cancelled
    branch: str
    started_at: datetime
    duration_seconds: int


@dataclass
class AccountStatus:
    user_id: str
    plan_tier: str
    concurrent_builds_used: int
    concurrent_builds_limit: int
    storage_used_gb: float
    storage_limit_gb: float


async def get_recent_builds(user_id: str, limit: int = 5) -> list[BuildSummary]:
    """
    Return the most recent builds for a user, newest first.

    For the take-home: returning mock/seeded data is fine.
    The key evaluation point is that this is wired as an ADK tool
    and the agent correctly invokes it when the user asks about builds.
    """
    # Mock data
    builds = [
        BuildSummary(
            build_id="b_001",
            pipeline="main-ci",
            status="passed",
            branch="main",
            started_at=datetime(2024, 5, 1, 10, 0),
            duration_seconds=120
        ),
        BuildSummary(
            build_id="b_002",
            pipeline="feature-x",
            status="failed",
            branch="feature-x",
            started_at=datetime(2024, 4, 30, 15, 30),
            duration_seconds=45
        ),
        BuildSummary(
            build_id="b_003",
            pipeline="main-ci",
            status="passed",
            branch="main",
            started_at=datetime(2024, 4, 29, 9, 0),
            duration_seconds=110
        )
    ]
    return builds[:limit]


async def get_account_status(user_id: str) -> AccountStatus:
    """
    Return current account status (plan, usage limits).

    For the take-home: mock data is fine.
    """
    return AccountStatus(
        user_id=user_id,
        plan_tier="pro",
        concurrent_builds_used=2,
        concurrent_builds_limit=5,
        storage_used_gb=15.2,
        storage_limit_gb=100.0
    )
    # TODO: implement
    raise NotImplementedError("Implement get_account_status()")
