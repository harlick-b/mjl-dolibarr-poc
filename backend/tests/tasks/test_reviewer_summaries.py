from datetime import datetime
from zoneinfo import ZoneInfo

from app.tasks.reviewer_summaries import dispatch_reviewer_summaries
from app.xlib.mail import MailRenderer


def test_summary_does_not_run_before_weekday_cutoff():
    assert (
        dispatch_reviewer_summaries(
            object(), datetime(2026, 12, 5, 9, tzinfo=ZoneInfo("Africa/Porto-Novo"))
        )
        == 0
    )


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
