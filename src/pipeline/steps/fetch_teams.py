import dataclasses
import logging

from src.pipeline.context import CompetitionContext, CompetitionType
from src.utils import EXPECTED_TEAM_NAMES, get_correct_team_name, team_filename


def fetch_teams(ctx: CompetitionContext) -> CompetitionContext:
    """Fetch teams for the competition and return an updated context."""
    teams = ctx.provider.get_teams(
        competition_id=ctx.competition_id,
        seasons=ctx.seasons,
    )
    # num_teams_expected is None for international competitions where count isn't fixed
    if ctx.num_teams_expected is not None and len(teams) != ctx.num_teams_expected:
        raise ValueError(f"Expected {ctx.num_teams_expected} teams, got {len(teams)}")
    if ctx.competition_type == CompetitionType.LEAGUE:
        names = {get_correct_team_name(name) for name in teams.values()}
        if unexpected := names - EXPECTED_TEAM_NAMES:
            raise ValueError(
                "Unexpected team names (add a TEAMS_FIX entry or update "
                "EXPECTED_TEAM_NAMES): "
                + ", ".join(f"{n!r} -> {team_filename(n)}.ics" for n in sorted(unexpected))
            )
    logging.info(f"Fetched {len(teams)} teams for competition {ctx.competition_id}")
    return dataclasses.replace(ctx, teams=teams)
