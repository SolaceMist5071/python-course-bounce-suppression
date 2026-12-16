from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from .infrai_email import EmailRequest, InfraiEmail


@dataclass(frozen=True)
class LearnerDeadline:
    learner_email: str
    course_name: str
    deadline: date


def deliver_deadline_notice(learner: LearnerDeadline, today: date, mail: InfraiEmail) -> dict[str, Any]:
    """Return a report row and send exactly one eligible learner reminder."""
    row = {"learner": learner.learner_email, "course": learner.course_name, "deadline": learner.deadline.isoformat()}
    if learner.deadline < today:
        row["status"] = "past_due"
        return row
    if mail.suppression_check(learner.learner_email):
        row["status"] = "suppressed"
        return row
    response = mail.send(
        EmailRequest(
            to=learner.learner_email,
            subject=f"{learner.course_name}: deadline reminder",
            body=f"Your {learner.course_name} work is due on {learner.deadline.isoformat()}.",
        ),
        request_id=f"deadline:{learner.course_name}:{learner.learner_email}:{learner.deadline.isoformat()}",
    )
    row["status"] = "sent"
    row["message_id"] = response.get("data", {}).get("message_id")
    return row


def record_hard_bounce(email: str, mail: InfraiEmail) -> dict[str, str]:
    mail.suppression_add(email, request_id=f"bounce:{email}")
    return {"learner": email, "status": "suppressed_after_bounce"}
