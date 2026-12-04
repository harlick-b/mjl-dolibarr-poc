import os
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from app.tasks.reviewer_summaries import dispatch_reviewer_summaries
from app.xlib.mail import MailRenderer


@pytest.mark.parametrize("day,hour", [(5, 9), (4, 7)])
def test_summary_does_not_run_before_weekday_cutoff(monkeypatch, day, hour):
    monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", "true")
    assert (
        dispatch_reviewer_summaries(
            object(),
            datetime(2026, 12, day, hour, tzinfo=ZoneInfo("Africa/Porto-Novo")),
        )
        == 0
    )


def test_command_refuses_disabled_auth_without_traceback():
    result = subprocess.run(
        [sys.executable, "-m", "app.tasks.reviewer_summaries"],
        env={
            **os.environ,
            "MJL_AUTH_MODE": "off",
            "DATABASE_URL": "postgresql+psycopg://test:test@127.0.0.1:1/mjl_test_unused",
        },
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert result.stderr == "Reviewer summary dispatch refused.\n"


def test_summary_template_renders_bounded_review_items():
    message = MailRenderer().render(
        "reviewer_summary",
        recipient_name="Awa",
        summary_date="04/12/2026",
        total_count=2,
        omitted_count=0,
        items=[
            {
                "project_name": "Projet <test>",
                "is_new": True,
                "activity_name": "Activité",
                "activity_reference": "ACT-1",
                "request_label": "Revue d’activité",
                "pta_name": "PTA 2026",
                "action_url": "https://example.invalid/execution/activities/1",
            }
        ],
    )
    assert "Projet &lt;test&gt;" in message.html
    assert "ACT-1" in message.text
