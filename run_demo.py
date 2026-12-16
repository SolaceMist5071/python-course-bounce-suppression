import argparse
from datetime import date, timedelta

from src.course_delivery import LearnerDeadline, deliver_deadline_notice
from src.infrai_email import InfraiEmail


parser = argparse.ArgumentParser()
parser.add_argument("recipient", help="email address for the demo reminder")
args = parser.parse_args()

today = date.today()
learner = LearnerDeadline(args.recipient, "Algebra I", today + timedelta(days=10))
print(deliver_deadline_notice(learner, today, InfraiEmail()))
