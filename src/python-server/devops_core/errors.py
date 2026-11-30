from __future__ import annotations


class ToolFailure(Exception):
    """An expected, client-visible failure with a stable code from contracts/tool-contracts.v1.json."""

    CODES = {"INVALID_ARGUMENT", "NOT_FOUND", "FORBIDDEN", "APPROVAL_REQUIRED", "APPROVAL_INVALID",
             "IDEMPOTENCY_CONFLICT", "PAYLOAD_TOO_LARGE"}

    def __init__(self, code: str, message: str):
        if code not in self.CODES:
            raise ValueError(f"unknown error code {code}")
        super().__init__(f"{code}: {message}")
        self.code, self.message = code, message

    def to_dict(self) -> dict:
        return {"error": {"code": self.code, "message": self.message}}
