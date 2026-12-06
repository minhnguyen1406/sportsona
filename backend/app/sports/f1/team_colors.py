"""Default team colours, used when a season entry has no colour of its own.

The per-season colour comes from FastF1's live-timing driver list
(``driver_entries.team_color``). That service is often unreachable, and it
has nothing before 2018, so this table is the fallback: one representative
colour per constructor id. A stored per-season colour always wins.

Values are the colours broadcast graphics use for each team, not sampled
from liveries. Add a row when a new constructor appears; an unknown id falls
back to ``None`` and the frontend draws a neutral tile.
"""

from __future__ import annotations

DEFAULT_TEAM_COLORS: dict[str, str] = {
    # Current grid
    "ferrari": "#E80020",
    "mclaren": "#FF8000",
    "mercedes": "#27F4D2",
    "red_bull": "#3671C6",
    "red_bull_racing": "#3671C6",
    "aston_martin": "#229971",
    "alpine": "#0093CC",
    "alpine_f1_team": "#0093CC",
    "williams": "#64C4FF",
    "haas_f1_team": "#B6BABD",
    "rb_f1_team": "#6692FF",
    # New for 2026 — approximations from each brand's launch identity, to be
    # replaced by the stored season colour once live timing provides one.
    "audi": "#BB0A30",
    "cadillac_f1_team": "#8A9099",
    # Recent former entries
    "sauber": "#52E252",
    "alfa_romeo": "#C92D4B",
    "alfa_romeo_racing": "#C92D4B",
    "alphatauri": "#5E8FAA",
    "toro_rosso": "#469BFF",
    "racing_point": "#F596C8",
    "force_india": "#F596C8",
    "renault": "#FFF500",
}


def default_team_color(constructor_id: str) -> str | None:
    return DEFAULT_TEAM_COLORS.get(constructor_id)
