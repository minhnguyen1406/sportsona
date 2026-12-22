"""Tests for the guard around LLM-written SQL.

The harness runs on SQLite, which has no roles, so these check the validator
and that the role switch happens before the untrusted query runs.
"""

from unittest.mock import MagicMock

import pytest

from app.common.sql_safety import READER_ROLE, SqlValidationError, execute_read_only, validate_select


@pytest.mark.parametrize("sql", [
    "SELECT set_config('role', 'none', true)",
    "SELECT U&\"\\0073et_config\"('role', 'none', true)",
    "SET ROLE postgres",
    "SELECT 1; SELECT 2",
])
def test_rejects_sql_that_could_leave_the_reader_role(sql):
    with pytest.raises(SqlValidationError):
        validate_select(sql)


def test_accepts_an_ordinary_stats_query():
    sql = "SELECT driver_id, SUM(points) FROM f1.race_results GROUP BY driver_id"

    assert validate_select(sql) == sql


def test_switches_to_the_reader_role_before_running_the_query():
    db = MagicMock()
    db.execute.return_value.fetchmany.return_value = []

    execute_read_only(db, "SELECT 1")

    statements = [str(call.args[0]) for call in db.execute.call_args_list]
    assert statements[-2:] == [f"SET LOCAL ROLE {READER_ROLE}", "SELECT 1"]
