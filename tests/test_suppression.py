import json
from datetime import date

from src.course_delivery import LearnerDeadline, deliver_deadline_notice
from src.infrai_email import InfraiEmail


class Reply:
    status = 200

    def __init__(self, body):
        self.body = json.dumps(body).encode()

    def read(self):
        return self.body


def test_suppressed_learner_is_reported_and_not_sent():
    calls = []

    def opener(request):
        calls.append((request.method, request.full_url))
        return Reply({"ok": True, "data": {"suppressed": True}})

    mail = InfraiEmail(key="test-key", opener=opener)
    result = deliver_deadline_notice(
        LearnerDeadline("bounced@example.edu", "Physics", date(2026, 11, 3)),
        date(2026, 10, 24),
        mail,
    )

    assert result["status"] == "suppressed"
    assert calls == [("GET", "https://api.infrai.cc/v1/email/suppression/check/bounced%40example.edu")]
