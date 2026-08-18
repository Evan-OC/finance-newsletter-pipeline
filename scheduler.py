"""Daily scheduler — keeps the pipeline running on a cron-like schedule."""

import schedule
import time
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [scheduler] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# Publish time: 7:00 AM ET on weekdays (adjust to your timezone)
PUBLISH_TIME = "07:00"
TIMEZONE = "US/Eastern"


def job():
    now = datetime.now()
    # Skip weekends (markets are closed)
    if now.weekday() >= 5:
        log.info("Weekend — skipping newsletter run")
        return

    log.info("Starting daily newsletter pipeline...")
    try:
        from main import run_pipeline
        run_pipeline(send=True)
        log.info("Pipeline completed successfully")
    except Exception as e:
        log.error(f"Pipeline failed: {e}", exc_info=True)


def main():
    log.info(f"Scheduler started. Newsletter runs at {PUBLISH_TIME} ET on weekdays.")
    schedule.every().day.at(PUBLISH_TIME).do(job)

    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
