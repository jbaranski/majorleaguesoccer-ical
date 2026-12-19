import dataclasses
import logging

from src.pipeline.context import CompetitionContext


def fetch_teams(ctx: CompetitionContext) -> CompetitionContext:
    """Collect the competition's teams from its fixtures and return an updated context."""
    teams = {}
    for f in ctx.fixtures:
        if f["competition_id"] == ctx.competition_id:
            teams[f["home_team_id"]] = f["home_team_name"]
            teams[f["away_team_id"]] = f["away_team_name"]
    # num_teams_expected is None for international competitions where count isn't fixed
    if ctx.num_teams_expected is not None and len(teams) != ctx.num_teams_expected:
        raise ValueError(f"Expected {ctx.num_teams_expected} teams, got {len(teams)}")
    logging.info(f"Fetched {len(teams)} teams for competition {ctx.competition_id}")
    return dataclasses.replace(ctx, teams=teams)
