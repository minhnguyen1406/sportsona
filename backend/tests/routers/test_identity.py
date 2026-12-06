"""Tests for the season identity endpoints (the data behind the avatar art)."""

from __future__ import annotations

from app.models import DriverEntry
from app.sports.f1.services.identity import is_classified
from tests._seed import (
    make_circuit,
    make_constructor,
    make_constructor_standing,
    make_driver,
    make_driver_standing,
    make_race,
    make_race_result,
    make_season,
)


def _seed_season(db, *, season=2025, color="#E80020"):
    """Two Ferrari drivers over two rounds; Leclerc retires from round 2."""
    make_season(db, season)
    make_circuit(db)
    make_driver(db, "charles_leclerc", "Charles", "Leclerc")
    make_driver(db, "lewis_hamilton", "Lewis", "Hamilton")
    make_constructor(db, "ferrari", "Ferrari")
    db.add(DriverEntry(season=season, driver_id="charles_leclerc", constructor_id="ferrari",
                       driver_number=16, driver_code="LEC", team_color=color))
    db.add(DriverEntry(season=season, driver_id="lewis_hamilton", constructor_id="ferrari",
                       driver_number=44, driver_code="HAM", team_color=color))
    r1 = make_race(db, season=season, round_number=1)
    r2 = make_race(db, season=season, round_number=2)
    make_race_result(db, race_id=r1.id, driver_id="charles_leclerc", constructor_id="ferrari", position=3, points=15.0)
    make_race_result(db, race_id=r1.id, driver_id="lewis_hamilton", constructor_id="ferrari", position=5, points=10.0)
    make_race_result(db, race_id=r2.id, driver_id="charles_leclerc", constructor_id="ferrari",
                     position=19, points=0.0, status="Retired")
    make_race_result(db, race_id=r2.id, driver_id="lewis_hamilton", constructor_id="ferrari", position=4, points=12.0)
    db.commit()


class TestIsClassified:
    def test_finishers_and_lapped_cars_are_classified(self):
        assert is_classified("Finished")
        assert is_classified("Lapped")
        assert is_classified("+1 Lap")

    def test_retirements_and_missing_status_are_not(self):
        assert not is_classified("Retired")
        assert not is_classified("Disqualified")
        assert not is_classified(None)


class TestDriverIdentity:
    def test_returns_code_number_team_colour_and_record(self, client, db_session):
        _seed_season(db_session)

        body = client.get("/api/v1/f1/drivers/charles_leclerc/identity?season=2025").json()

        assert (body["code"], body["number"], body["family_name"]) == ("LEC", 16, "Leclerc")
        assert body["constructor"] == {"constructor_id": "ferrari", "name": "Ferrari", "color": "#E80020"}
        assert [r["round"] for r in body["rounds"]] == [1, 2]

    def test_retirement_is_not_classified_even_with_a_position(self, client, db_session):
        """FastF1 fills ``position`` for retirements; the art must not draw a
        DNF as a P19 finish."""
        _seed_season(db_session)

        rounds = client.get("/api/v1/f1/drivers/charles_leclerc/identity?season=2025").json()["rounds"]

        assert rounds[0]["classified"] is True
        assert (rounds[1]["position"], rounds[1]["classified"]) == (19, False)

    def test_defaults_to_latest_season_with_results(self, client, db_session):
        _seed_season(db_session, season=2025)

        body = client.get("/api/v1/f1/drivers/charles_leclerc/identity").json()

        assert body["season"] == 2025

    def test_unknown_driver_is_404(self, client):
        assert client.get("/api/v1/f1/drivers/nobody/identity").status_code == 404

    def test_season_without_results_is_404(self, client, db_session):
        _seed_season(db_session)

        assert client.get("/api/v1/f1/drivers/charles_leclerc/identity?season=2019").status_code == 404

    def test_falls_back_to_default_team_colour(self, client, db_session):
        """Live timing is often unreachable, so entries usually have no
        colour; the known-teams table fills in."""
        _seed_season(db_session, color=None)

        driver = client.get("/api/v1/f1/drivers/charles_leclerc/identity").json()
        team = client.get("/api/v1/f1/constructors/ferrari/identity").json()

        assert driver["constructor"]["color"] == "#E80020"
        assert team["color"] == "#E80020"

    def test_missing_entry_leaves_code_number_colour_null(self, client, db_session):
        """Pre-2018 seasons and partial syncs have results but no entry row."""
        make_season(db_session, 2012)
        make_circuit(db_session)
        make_driver(db_session, "kimi", "Kimi", "Räikkönen")
        make_constructor(db_session, "lotus", "Lotus")
        race = make_race(db_session, season=2012, round_number=1)
        make_race_result(db_session, race_id=race.id, driver_id="kimi", constructor_id="lotus")
        db_session.commit()

        body = client.get("/api/v1/f1/drivers/kimi/identity").json()

        assert (body["code"], body["number"], body["constructor"]["color"]) == (None, None, None)


class TestConstructorIdentity:
    def test_sums_both_cars_per_round(self, client, db_session):
        _seed_season(db_session)

        body = client.get("/api/v1/f1/constructors/ferrari/identity?season=2025").json()

        assert body["color"] == "#E80020"
        assert body["rounds"] == [{"round": 1, "points": 25.0}, {"round": 2, "points": 12.0}]

    def test_lists_drivers_by_number(self, client, db_session):
        _seed_season(db_session)

        drivers = client.get("/api/v1/f1/constructors/ferrari/identity").json()["drivers"]

        assert [(d["code"], d["number"]) for d in drivers] == [("LEC", 16), ("HAM", 44)]

    def test_unknown_constructor_is_404(self, client):
        assert client.get("/api/v1/f1/constructors/nobody/identity").status_code == 404


class TestStandingsCarryAvatarData:
    """Standings rows include what their avatar tile draws, so the table
    doesn't need a second request per row."""

    def test_driver_rows_carry_code_and_team_colour(self, client, db_session):
        _seed_season(db_session)
        make_driver_standing(db_session, season=2025, round_number=2, driver_id="charles_leclerc")
        db_session.commit()

        row = client.get("/api/v1/f1/seasons/2025/standings/drivers").json()[0]

        assert (row["code"], row["team_color"]) == ("LEC", "#E80020")

    def test_constructor_rows_carry_colour(self, client, db_session):
        _seed_season(db_session, color=None)
        make_constructor_standing(db_session, season=2025, round_number=2, constructor_id="ferrari")
        db_session.commit()

        row = client.get("/api/v1/f1/seasons/2025/standings/constructors").json()[0]

        assert row["color"] == "#E80020"

    def test_season_without_entries_leaves_them_null(self, client, db_session):
        make_season(db_session, 2012)
        make_driver(db_session, "kimi", "Kimi", "Räikkönen")
        make_driver_standing(db_session, season=2012, round_number=1, driver_id="kimi")
        db_session.commit()

        row = client.get("/api/v1/f1/seasons/2012/standings/drivers").json()[0]

        assert (row["code"], row["team_color"]) == (None, None)
