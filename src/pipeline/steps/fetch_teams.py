import dataclasses
import logging

from src.pipeline.context import CompetitionContext


def fetch_teams(ctx: CompetitionContext) -> CompetitionContext:
    """Collect the competition's teams from its fixtures and return an updated context."""
    # Teams come from the schedule rather than standings, which aren't published
    # until a season is under way. Must run after fetch_fixtures.
    teams = {
        f[f"{side}_team_id"]: f[f"{side}_team_name"]
        for f in ctx.fixtures
        if f["competition_id"] == ctx.competition_id
        for side in ("home", "away")
    }
    # num_teams_expected is None for international competitions where count isn't fixed
    if ctx.num_teams_expected is not None and len(teams) != ctx.num_teams_expected:
        raise ValueError(f"Expected {ctx.num_teams_expected} teams, got {len(teams)}")
    logging.info(f"Fetched {len(teams)} teams for competition {ctx.competition_id}")
    return dataclasses.replace(ctx, teams=teams)
