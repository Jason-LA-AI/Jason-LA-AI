"""Count exported application-log funnel events by source (no raw log output)."""
import argparse
import csv
import re
import sys
from collections import Counter

PATTERN = re.compile(r"quote_funnel event=(visit|estimate|manual|submitted|quote_submitted|sms_clicked|quote_started|quote_completed|contact_clicked|phone_clicked|email_clicked|wechat_clicked|line_clicked) source=(WEBSITE|FACEBOOK|XIAOHONGSHU|GOOGLE|REFERRAL|OTHER|UNKNOWN|CHATGPT|GEMINI|CLAUDE|PERPLEXITY|COPILOT|MUSE|BING|DIRECT|WECHAT|LINE)(?:\s|$)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log_file", help="UTF-8 exported application log")
    args = parser.parse_args()
    counts = Counter()
    with open(args.log_file, encoding="utf-8") as log:
        for line in log:
            match = PATTERN.search(line)
            if match:
                event, source = match.groups()
                counts[source, "quote_submitted" if event == "submitted" else event] += 1
    writer = csv.writer(sys.stdout)
    events = ("visit", "estimate", "manual", "quote_submitted", "sms_clicked", 'quote_started', 'quote_completed', 'contact_clicked', 'phone_clicked', 'email_clicked', 'wechat_clicked', 'line_clicked')
    writer.writerow(("source", *events))
    for source in sorted({source for source, _ in counts}):
        writer.writerow((source, *(counts[source, event] for event in events)))


if __name__ == "__main__":
    main()
