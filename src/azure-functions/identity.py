"""Episode 7: derive the caller's identity ONLY from the platform-validated principal.

App Service Authentication ("Easy Auth") validates the Microsoft Entra access token (issuer, audience, allowed client
applications) BEFORE the request reaches the Functions host, then passes the validated claims to the app in the
X-MS-CLIENT-PRINCIPAL header (base64 JSON). The MCP extension exposes request headers to the tool at
context["transport"]["properties"]["headers"].

Rules this module enforces (fail closed):
- trust X-MS-CLIENT-PRINCIPAL only when the platform that sets it is enabled (WEBSITE_AUTH_ENABLED=True, an
  environment variable set by App Service, not by the caller) and the identity provider is Microsoft Entra ID ("aad");
- never take identity, roles or approval state from tool arguments or any other caller-controlled header;
- a function key is not an identity: with keys only, there is no principal and the caller is UNAUTHENTICATED;
- the returned actor is pseudonymous (a hash of tenant + object id): no names or e-mail addresses in tool output or logs.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
from dataclasses import dataclass, field

OID = ("http://schemas.microsoft.com/identity/claims/objectidentifier", "oid")
TID = ("http://schemas.microsoft.com/identity/claims/tenantid", "tid")
CLIENT = ("azp", "appid")
ROLE_TYPES = ("roles", "http://schemas.microsoft.com/ws/2008/06/identity/claims/role")


class Unauthenticated(Exception):
    """No platform-validated principal: the tool must refuse."""


@dataclass(frozen=True)
class Caller:
    actor: str                       # "entra:<16 hex>" pseudonymous, stable per tenant + user/app
    tenant_hash: str
    client_app: str | None           # the application that obtained the token (azp/appid); public client ids are not secret
    roles: tuple[str, ...] = field(default_factory=tuple)
    source: str = "app-service-authentication"

    def has_role(self, role: str) -> bool:
        return role in self.roles

    def to_dict(self) -> dict:
        return {"actor": self.actor, "tenant": self.tenant_hash, "client_app": self.client_app,
                "roles": list(self.roles), "identity_source": self.source}


def _headers(context: dict | None) -> dict[str, str]:
    raw = (((context or {}).get("transport") or {}).get("properties") or {}).get("headers") or {}
    out: dict[str, str] = {}
    for k, v in raw.items():
        out[str(k).lower()] = v[0] if isinstance(v, list) and v else str(v)
    return out


def _claims(principal: dict, types: tuple[str, ...]) -> list[str]:
    return [c.get("val", "") for c in principal.get("claims", []) if c.get("typ") in types]


def caller_from_context(context: dict | None, env: dict | None = None) -> Caller:
    env = os.environ if env is None else env
    if env.get("WEBSITE_AUTH_ENABLED", "").lower() != "true":
        raise Unauthenticated("App Service Authentication is not enabled; identity headers would be caller-controlled")
    h = _headers(context)
    encoded = h.get("x-ms-client-principal", "")
    if not encoded:
        raise Unauthenticated("no platform-validated principal on this request")
    if h.get("x-ms-client-principal-idp", "aad").lower() != "aad":
        raise Unauthenticated("identity provider is not Microsoft Entra ID")
    try:
        principal = json.loads(base64.b64decode(encoded, validate=False))
    except (binascii.Error, ValueError) as e:
        raise Unauthenticated(f"principal is not valid base64 JSON: {type(e).__name__}") from None
    oid, tid = _claims(principal, OID), _claims(principal, TID)
    if not oid or not tid:
        raise Unauthenticated("principal lacks object id or tenant id")
    allowed_tenant = env.get("COURSE_ALLOWED_TENANT")
    if allowed_tenant and tid[0].lower() != allowed_tenant.lower():
        raise Unauthenticated("token tenant is not the course tenant")
    tenant_hash = hashlib.sha256(tid[0].encode()).hexdigest()[:12]
    actor = "entra:" + hashlib.sha256(f"{tid[0]}/{oid[0]}".encode()).hexdigest()[:16]
    client = (_claims(principal, CLIENT) or [None])[0]
    roles = tuple(sorted(set(_claims(principal, ROLE_TYPES))))
    return Caller(actor=actor, tenant_hash=tenant_hash, client_app=client, roles=roles)
