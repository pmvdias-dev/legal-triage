import random
import time
from functools import lru_cache

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError, EndpointConnectionError, ReadTimeoutError

from .config import settings

RETRYABLE = {"ThrottlingException", "ServiceUnavailableException", "ModelTimeoutException",
             "InternalServerException", "TooManyRequestsException"}


@lru_cache
def bedrock():
    # retries disabled in botocore: we retry ourselves so the behaviour is visible and testable
    return boto3.client("bedrock-runtime", region_name=settings.AWS_REGION,
                        config=Config(read_timeout=90, retries={"max_attempts": 0}))


@lru_cache
def s3():
    return boto3.client("s3", region_name=settings.AWS_REGION)


def _wait(i: int) -> float:
    return min(2 ** i * 2, 30) + random.random()        # 2s, 4s, 8s, 16s... capped at 30s, plus jitter


def retry(fn, attempts: int = 6):
    """Exponential backoff for throttling/timeouts only. AccessDenied, Validation etc. are raised at once.
    Account-level Bedrock quotas can be low, so waits are long enough (up to ~1 min total) to ride them out."""
    for i in range(attempts):
        try:
            return fn()
        except ClientError as e:
            if e.response["Error"]["Code"] in RETRYABLE and i < attempts - 1:
                time.sleep(_wait(i))
                continue
            raise
        except (ReadTimeoutError, EndpointConnectionError):
            if i < attempts - 1:
                time.sleep(_wait(i))
                continue
            raise
