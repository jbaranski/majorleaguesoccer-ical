# Development Guide

This guide covers how to set up and run the Python code in the `src/` directory locally.

## Prerequisites

- Python 3.13 or higher
- pip or pipenv for package management

## Environment Setup

1. Install pipenv if you don't have it:
```bash
pip install pipenv
```

2. Create the virtual environment and install dependencies (including dev dependencies):
```bash
pipenv install -d
```

3. Activate the virtual environment:
```bash
pipenv shell
```

## Environment Variables

The application reads these environment variables (see `src/main.py`). The `generate_calendar` GitHub Action takes them from the repository's Actions variables of the same name.

### Required Variables

- **MLS_SEASONS**: Comma-separated list of season ID and year pairs in the format `season_id:season_year,season_id:season_year`
  - Example: `MLS-SEA-0002KB:2027,MLS-SEA-0001KA:2026`
  - Fixtures are fetched for every listed season, limited to matches dated within that season's year (Jan 1 to Dec 31)
  - Teams come from the standings of the listed seasons, so at least one of them must have standings published (see [Troubleshooting](#troubleshooting))
  - List season IDs with `curl -X GET https://stats-api.mlssoccer.com/competitions/MLS-COM-000001/seasons | jq .`
  - Check a season's fixtures with `curl -X GET "https://stats-api.mlssoccer.com/matches/seasons/MLS-SEA-0002KB?match_date%5Bgte%5D=2027-01-01&match_date%5Blte%5D=2027-12-31&per_page=1000" | jq '.schedule | length'`. The `match_date` filter is required: without it the API returns `400 Bad Request`, which is easy to mistake for an empty schedule

- **MLS_LEAGUE**: The league competition ID, used to fetch standings
  - It's `MLS-COM-000001`
  - List competition IDs with `curl -X GET https://stats-api.mlssoccer.com/competitions | jq .`

- **OUTPUT_ROOT**: The root directory where generated calendar files will be saved
  - Example: `/Users/user/development/majorleaguesoccer-ical` or `.` for current directory
  - Calendar files will be created in `{OUTPUT_ROOT}/calendars/`

### Optional Variables

- **MLS_LEAGUE_COMPETITIONS**: Comma-separated list of competition IDs whose fixtures go into the league calendars. Fixtures from any other competition are dropped
  - Example: `MLS-COM-000001,MLS-COM-000002,MLS-COM-000005,MLS-COM-000006,MLS-COM-000007,MLS-COM-00000K,MLS-COM-00002S,MLS-COM-00002U,MLS-COM-00002V,MLS-COM-000034` (the competitions `COMPETITION_FILENAME_MAP` in `src/utils.py` writes to `mls.ics`)
  - Include `MLS-COM-000002` to get MLS Cup Playoffs fixtures and `mlsplayoffs.ics`
  - If empty, a warning is logged and no fixtures are fetched

- **MLS_NUM_TEAMS_EXPECTED**: Expected number of teams in the league (defaults to 30). The run fails if the standings return a different count
  - Example: `30`

- **LOG_LEVEL**: Set to `DEBUG` for verbose logging, otherwise defaults to `INFO`
  - Example: `DEBUG` or `INFO`

International calendars are currently disabled (commented out in `src/main.py`). The workflow still passes `MLS_INTERNATIONAL_COMPETITIONS`, but nothing reads it.

### Setting Environment Variables

You can set environment variables either by exporting them in your shell session or by passing them inline when running the application.

#### Using export (Linux/macOS)

```bash
export MLS_SEASONS="MLS-SEA-0002KB:2027,MLS-SEA-0001KA:2026"
export MLS_LEAGUE="MLS-COM-000001"
export OUTPUT_ROOT="."
export LOG_LEVEL="DEBUG"
export MLS_NUM_TEAMS_EXPECTED="30"
export MLS_LEAGUE_COMPETITIONS="MLS-COM-000001,MLS-COM-000002,MLS-COM-000005,MLS-COM-000006,MLS-COM-000007,MLS-COM-00000K,MLS-COM-00002S,MLS-COM-00002U,MLS-COM-00002V,MLS-COM-000034"
```

These will persist for your current shell session.

## Running the Application

### Using Python directly

```bash
python -m src.main
```

### Using pipenv

```bash
pipenv run python -m src.main
```

### With environment variables inline

```bash
MLS_SEASONS="MLS-SEA-0002KB:2027,MLS-SEA-0001KA:2026" MLS_LEAGUE="MLS-COM-000001" OUTPUT_ROOT="." LOG_LEVEL="DEBUG" MLS_NUM_TEAMS_EXPECTED="30" MLS_LEAGUE_COMPETITIONS="MLS-COM-000001,MLS-COM-000002,MLS-COM-000005,MLS-COM-000006,MLS-COM-000007,MLS-COM-00000K,MLS-COM-00002S,MLS-COM-00002U,MLS-COM-00002V,MLS-COM-000034" python -m src.main
```

## Output

The application will:

1. Fetch teams (from standings) and fixtures from the MLS Stats API
2. Check every team name against `EXPECTED_TEAM_NAMES` in `src/utils.py` and stop before writing anything if one isn't there (see [Troubleshooting](#troubleshooting))
3. Generate iCalendar (.ics) files for each team
4. Save calendar files to `{OUTPUT_ROOT}/calendars/`
5. Calendar files are named using the team name after `TEAMS_FIX` corrections (lowercased, spaces/punctuation removed)
   - Example: `dcunited.ics`, `intermiamicf.ics`
   - Each team also gets `_home.ics` and `_away.ics` variants
   - A master `mls.ics` contains all league fixtures deduplicated
   - A master `mlsplayoffs.ics` contains only MLS Cup Playoffs fixtures (requires `MLS-COM-000002` in `MLS_LEAGUE_COMPETITIONS`)

## Architecture

The application uses a pipeline/plugin architecture:

```
src/
  pipeline/
    context.py          # CompetitionContext frozen dataclass + CompetitionType enum
    steps/
      fetch_teams.py    # Fetches teams via the data provider; checks names against EXPECTED_TEAM_NAMES
      fetch_fixtures.py # Fetches fixtures via the data provider
      generate.py       # Generates FootballCalendar objects
      write.py          # Writes .ics files to disk
      aggregate.py      # International calendar aggregation (currently disabled)
  providers/
    base.py             # DataProvider Protocol
    mls_stats_api.py    # MLSStatsAPIProvider implementation
  football_calendar.py  # FootballCalendar + FootballCalendarEvent dataclasses
  utils.py              # TEAMS_FIX, EXPECTED_TEAM_NAMES, competition maps, helpers
  main.py               # Thin orchestrator
```

Each pipeline step is a function `(CompetitionContext) -> CompetitionContext`. Context is immutable (`frozen=True`); steps return updated copies via `dataclasses.replace`.

## Updating Dependencies

This project uses pipenv for dependency management. The `requirements.txt` file is generated from the Pipfile and is used by the GitHub Action for CI/CD.

### Adding or updating dependencies

1. Add or update dependencies in the Pipfile using pipenv:
```bash
# Add a new production dependency
pipenv install <package-name>

# Add a new dev dependency
pipenv install -d <package-name>

# Update all dependencies
pipenv update
```

2. After modifying dependencies, regenerate `requirements.txt` for the GitHub Action:
```bash
pipenv requirements > requirements.txt
```

## Development Tips

1. Use `LOG_LEVEL=DEBUG` to see detailed logging output
2. The application validates that all required environment variables are set before running
3. At least one season in `MLS_SEASONS` must have standings in the API, because the team list comes from standings
4. Always regenerate `requirements.txt` after updating dependencies in Pipfile

## Troubleshooting

### Missing environment variables
If you see `AssertionError`, check that all required environment variables are set:
- MLS_SEASONS
- MLS_LEAGUE
- OUTPUT_ROOT

### Incorrect number of teams
`Expected 30 teams, got N` means the standings returned a different number of teams than `MLS_NUM_TEAMS_EXPECTED`. Adjust it if the league really changed size.

`got 0` usually means none of the seasons in `MLS_SEASONS` has standings yet. That happens at the start of a new season: keep the previous season in `MLS_SEASONS` so its standings supply the team list. For the 2027 sprint season no standings are available yet, so `MLS_SEASONS` includes 2026 (`MLS-SEA-0002KB:2027,MLS-SEA-0001KA:2026`). Remove 2026 once the 2027 standings are published, or 2026 fixtures will stay in the calendars.

### Unexpected team names
`Unexpected team names (add a TEAMS_FIX entry or update EXPECTED_TEAM_NAMES): 'Red Bull New York' -> redbullnewyork.ics` means the API returned a team name that, after `TEAMS_FIX` corrections, isn't one of the 30 names we publish calendars for. The run stops before writing any files.

- **The API renamed a team:** add a `TEAMS_FIX` entry in `src/utils.py` mapping the new name back to the existing one, so the calendar URL people subscribed to keeps updating
- **A team was added, or you are deliberately renaming a calendar:** add the name to `EXPECTED_TEAM_NAMES`, and update the team lists in `README.md` and `client/src/app/home/home.component.ts`. Renaming changes the `.ics` URL, so existing subscribers stop getting updates
