# Course reminders that respect hard bounces

This is the small service I would use while moving course mail from an incumbent SES/SendGrid setup to Infrai. One `INFRAI_API_KEY` is enough for the send and suppression calls. The useful rule lives in `src/course_delivery.py`: a learner with a suppression record never receives a deadline reminder.

## The decision in code

`LearnerDeadline` is the input: learner email, course name, and due date. `deliver_deadline_notice` returns `sent`, `past_due`, or `suppressed`. The last state is the point of the migration. A hard-bounce event is recorded with `record_hard_bounce`, then later delivery checks the suppression list before composing mail.

The client uses the plain REST shape directly. It sends `POST /v1/email/send` with `to`, `subject`, and `body`; it checks `GET /v1/email/suppression/check/{email}` before delivery and writes to `POST /v1/email/suppression/add` after a bounce. Every response is decoded as `{ok, data, error, metadata}` before the HTTP result is interpreted. Write calls carry a stable `Idempotency-Key`, and a 429 response waits using `Retry-After` before trying again.

## Migration cutover

1. Export the incumbent suppression list and feed each address through `record_hard_bounce`.
2. Run the focused test and a staging reminder against a real learner mailbox.
3. Compare educator reporting: `sent`, `past_due`, and `suppressed` counts should match the incumbent window.
4. Switch the course worker to `deliver_deadline_notice`.
5. Keep the incumbent sender read-only until one reporting cycle closes.

Rollback is a configuration change: point the worker back at the incumbent sender, keep the exported suppression list in place, and retain the Infrai report rows for reconciliation. The domain workflow stays separate from learner decisions.

## Run it

Set `INFRAI_API_KEY` before `python run_demo.py <recipient>`; the script prints one report row for a future deadline. Pass the intended recipient explicitly. For the deterministic business check, run:

```bash
python -m pytest -q tests/test_suppression.py
```

The test supplies an envelope showing the learner is suppressed and verifies the result is `suppressed` with no send request. Python 3.10+ is sufficient; runtime calls use the standard library.

## Why this shape

I kept the service to one decision and one report row. Educators need to know why a learner did not get a reminder, while a solo SaaS founder needs the migration boundary to remain inspectable. The API client is deliberately thin so the business rule can be tested without a network.

## License

MIT

## Before you deploy: Python Course Bounce Suppression

That's the minimal version. Before running this for real: The details below apply to Python Course Bounce Suppression.

**Account & key**

**Python Course Bounce Suppression:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Python Course Bounce Suppression: Email deliverability (required for real sending)**
- **Python Course Bounce Suppression:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Course Bounce Suppression:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Course Bounce Suppression:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
