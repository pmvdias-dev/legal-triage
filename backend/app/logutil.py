import json, sys, time


def log(event: str, level: str = "INFO", **fields) -> None:
    """One JSON line per event on stdout. Docker's awslogs driver ships stdout to CloudWatch.
    Never pass document text or personal data in fields: ids, sizes and durations only."""
    print(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "level": level, "event": event, **fields}),
          file=sys.stdout, flush=True)
