import dataclasses
import logging
from collections import defaultdict

from src.football_calendar import FootballCalendar, FootballCalendarEvent
from src.pipeline.context import CompetitionContext, CompetitionType
from src.utils import EXPECTED_TEAM_NAMES, competition_filenames, get_correct_team_name


def generate_calendars(ctx: CompetitionContext) -> CompetitionContext:
    """Generate per-team and master calendar objects."""
    season_years_str = ",".join([year for _, year in ctx.seasons])
    calendars: list[FootballCalendar] = []

    if ctx.competition_type == CompetitionType.LEAGUE:
        # Build per-team fixture maps and per-competition-filename fixture groups
        fixtures_map: dict[str, list[dict]] = defaultdict(list)
        comp_groups: dict[str, dict[str, dict]] = defaultdict(dict)

        for fixture in ctx.fixtures:
            home_id = fixture.get("home_team_id")
            away_id = fixture.get("away_team_id")
            if home_id in ctx.teams:
                fixtures_map[home_id].append(fixture)
            if away_id in ctx.teams:
                fixtures_map[away_id].append(fixture)
            for comp_file in competition_filenames(fixture["competition_id"]):
                comp_groups[comp_file][fixture["match_id"]] = fixture

        for t_id, team_fixtures in fixtures_map.items():
            team_name = get_correct_team_name(ctx.teams[t_id])
            if team_name not in EXPECTED_TEAM_NAMES:
                raise ValueError(
                    f"Unexpected team name {team_name!r} (add a TEAMS_FIX entry "
                    "or update EXPECTED_TEAM_NAMES)"
                )
            cal = FootballCalendar.to_football_calendar(
                team_name,
                season_years_str,
                FootballCalendarEvent.to_football_calendar_events(team_fixtures),
            )
            calendars.append(cal)
            logging.info(
                f"Calendar generated: num_fixtures={len(team_fixtures)}, "
                f"team={t_id}|{team_name}, seasons={season_years_str}"
            )

        # One master calendar per unique competition filename group
        for comp_file, group_fixtures in comp_groups.items():
            master_cal = FootballCalendar.to_football_calendar(
                comp_file,
                season_years_str,
                FootballCalendarEvent.to_football_calendar_events(
                    list(group_fixtures.values())
                ),
                is_competition_calendar=True,
            )
            calendars.append(master_cal)
            logging.info(
                f"Calendar generated: num_fixtures={len(group_fixtures)}, "
                f"competition_file={comp_file}, seasons={season_years_str}"
            )

    else:
        # International mode: per-team calendars from all competition fixtures
        fixtures_map = defaultdict(list)

        for fixture in ctx.fixtures:
            home_id = fixture.get("home_team_id")
            away_id = fixture.get("away_team_id")
            if home_id in ctx.teams:
                fixtures_map[home_id].append(fixture)
            if away_id in ctx.teams:
                fixtures_map[away_id].append(fixture)

        for t_id, team_fixtures in fixtures_map.items():
            team_name = get_correct_team_name(ctx.teams[t_id])
            cal = FootballCalendar.to_football_calendar(
                team_name,
                season_years_str,
                FootballCalendarEvent.to_football_calendar_events(team_fixtures),
            )
            calendars.append(cal)
            logging.info(
                f"International calendar generated: num_fixtures={len(team_fixtures)}, "
                f"team={t_id}|{team_name}, seasons={season_years_str}, "
                f"competition={ctx.competition_id}"
            )

        for comp_file in competition_filenames(ctx.competition_id):
            master_cal = FootballCalendar.to_football_calendar(
                comp_file,
                season_years_str,
                FootballCalendarEvent.to_football_calendar_events(ctx.fixtures),
                is_competition_calendar=True,
            )
            calendars.append(master_cal)
            logging.info(
                f"International master calendar generated: num_fixtures={len(ctx.fixtures)}, "
                f"competition={ctx.competition_id}, seasons={season_years_str}"
            )

    return dataclasses.replace(ctx, calendars=calendars)
