# Chapter 7: answers

**MCP-07-Q1** — A. It proves only that the caller holds a shared secret; it names no user or application and carries no roles.

A key is possession of a shared value. Anyone with a copy looks identical to the server, so it cannot support per-user authorization or a meaningful audit trail. An Entra token names the caller, the client application and the audience.

**MCP-07-Q2** — C. The real caller from the token; the forged user and role are ignored.

App Service Authentication replaces any caller-sent X-MS-CLIENT-PRINCIPAL with the principal built from the token it validated. The recorded run returned the same actor as the plain valid-token call, with an empty roles list.

**MCP-07-Q3** — B. validation.defaultAuthorizationPolicy.allowedApplications

allowedApplications lists the client application ids the platform admits. In this chapter it holds the Azure CLI and VS Code public clients; in Chapters 9 and 10 it is narrowed to the gateway's identity only.

**MCP-07-Q4** — False

identity.py first checks WEBSITE_AUTH_ENABLED, which App Service sets only when authentication is on. Without it, the function raises Unauthenticated and the tool returns UNAUTHENTICATED, because the header would be caller-controlled.

**MCP-07-Q5** — B. roles [], because the CLI may return a cached token issued before the assignment.

Roles are claims inside a token, fixed when it was issued. The course hit exactly this: requesting a token for a different scope string (api://<app id>/.default) returned a new token containing the role.

**MCP-07-Q6** — D. In the Microsoft Entra tenant, outside any resource group.

Entra ID is a tenant service. Deleting the resource group leaves app registrations in place, which is why cleanup deletes your own app by its object id as a separate step.

**MCP-07-Q7** — A. The token's audience is Azure Resource Manager, not api://<app id>, so App Service Authentication rejects it.

Audience validation is per API. The spoofing matrix recorded exactly this case (a valid ARM token for the same user) as 401. Request --scope api://<app id>/user_impersonation instead.

**MCP-07-Q8** — A. The header is trustworthy only because App Service Authentication replaces it after validating a token; without the platform anyone can send it, so the code must fail closed.

The recorded spoofing run showed the platform overwriting a forged header with the validated principal. Outside that platform the header is just text a caller chose. Fail-closed code reads it only when WEBSITE_AUTH_ENABLED is True and refuses otherwise.
