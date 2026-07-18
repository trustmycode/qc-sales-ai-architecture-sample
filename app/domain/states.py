from enum import StrEnum


class DealStatus(StrEnum):
    REJECTED = "REJECTED"
    REOPENED = "REOPENED"


class JobStatus(StrEnum):
    READY = "READY"
    RUNNING = "RUNNING"
    DONE = "DONE"
    DEAD = "DEAD"
    AUTH_FAILED = "AUTH_FAILED"


class DeliveryStatus(StrEnum):
    READY = "READY"
    RUNNING = "RUNNING"
    RETRY = "RETRY"
    SENT = "SENT"
    DEAD = "DEAD"
    AUTH_FAILED = "AUTH_FAILED"
