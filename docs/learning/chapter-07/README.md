# Chapter 7: Secure remote MCP with Microsoft Entra ID

_A key proves possession; a validated token proves who is calling_

**Study guide (PDF):** [MCP_07_Entra_Security_Study_Guide.pdf](../pdf/MCP_07_Entra_Security_Study_Guide.pdf) · **Lab folder:** [episodes/07-entra-identity](https://github.com/joyjeet/MCP-Masterclass-2027/tree/main/episodes/07-entra-identity) · tags `ep07-start` → `ep07-end`

## Learning objectives
1. Explain why an Azure Functions key proves possession but not identity, and replace it with Microsoft Entra ID access tokens validated by App Service Authentication.
2. Configure a single-tenant API app registration (identifier URI, user_impersonation scope, DevOps.Approver app role, pre-authorized clients) and enable authsettingsV2 from Bicep.
3. Implement a fail-closed identity function that reads the caller only from the platform-validated X-MS-CLIENT-PRINCIPAL header.
4. Run the live spoofing matrix and interpret each result: 401 for no token, forged header, function key and wrong audience; the real caller for a valid token with a forged header.
5. Demonstrate that app roles come from Microsoft Entra ID through a new token after a role assignment, never from headers or tool arguments.

![Entra token validation by App Service Authentication, and the identity chain into identity.py. Entra ID sits outside the resource group.](../../architecture/diagrams/png/07-entra-authentication.png)

_Entra token validation by App Service Authentication, and the identity chain into identity.py. Entra ID sits outside the resource group._

## Concepts

### A key is possession, a token is identity

The Chapter 6 endpoint accepted any request that carried the `mcp_extension` system key. A key is a shared secret:
whoever holds a copy can call, and the server cannot tell **who** that is. It cannot carry roles, it does not expire
on its own, and every caller looks the same in an audit log.

A Microsoft Entra access token is issued to a specific user or application for a specific API. It names the
issuer (`iss`), the audience (`aud`), the client application (`azp`), the delegated scope (`scp`) and any app
roles (`roles`), and it expires. The server can check all of these before any tool code runs.

### App Service Authentication validates before your code runs

App Service Authentication (often called Easy Auth) runs in front of the Functions host. With `authsettingsV2` it:
- rejects requests without a valid token (`Return401`, with a `WWW-Authenticate` header);
- checks the issuer (your tenant, v2.0 endpoint), the allowed audiences and the **allowed client applications**;
- forwards the validated claims to the app in `X-MS-CLIENT-PRINCIPAL` (base64 JSON), replacing any copy the caller sent.

**Authentication** (who is calling) happens in the platform. **Authorization** (what this caller may do) happens in
your code, from those validated claims only.

### A trusted identity chain fails closed

`identity.py` trusts `X-MS-CLIENT-PRINCIPAL` only when the platform that sets it is on: `WEBSITE_AUTH_ENABLED` is
`True` (an environment variable set by App Service, not by the caller), the identity provider is Entra (`aad`), the
principal has an object id and a tenant id, and the tenant matches `COURSE_ALLOWED_TENANT`. Any doubt raises
`Unauthenticated`, which the tool returns as the contract error `UNAUTHENTICATED`.

The same code deployed **without** authentication in front of it would otherwise trust a header anyone can send.
The environment check closes that gap.

### Pseudonymous actors

The actor is `entra:` plus a short SHA-256 hash of tenant id and object id. It is stable, so an audit log can show
that the same caller acted twice, but it contains no name, e-mail address or raw object id. The tenant is reported
as a hash too.

### Roles come from Entra, in a new token

App roles such as `DevOps.Approver` are defined on the API app registration and assigned to users on its service
principal. They appear in the `roles` claim of tokens issued **after** the assignment. A forged header claiming the
role changes nothing, because the platform replaces it. A token cached by the Azure CLI from before the assignment
still has no role.

### Entra ID is a tenant service

Microsoft Entra ID is not a resource inside your Azure resource group. App registrations and service principals
live in the tenant, so deleting the resource group does **not** delete them. Clean them up separately, by the object
id you recorded, and only your own.

## Lab steps (summary)

1. **Create the API app registration** — Register a single-tenant API with identifier URI api://<app id>, token version 2, the user_impersonation scope, the DevOps.Approver role and two pre-authorized public clients.
2. **Turn on App Service Authentication from Bicep** — Redeploy the Chapter 6 template with authClientId so the platform validates Entra tokens and serves protected resource metadata.
3. **Read the caller only from the validated principal** — Implement and test caller_from_context, which fails closed in every doubtful case.
4. **Discover how to sign in: protected resource metadata** — Read the metadata document that tells MCP clients which authorization server and scope to use.
5. **Spoofing matrix: requests that must fail** — Show that no token, a forged identity header, the function key and a wrong-audience token are all refused before tool code runs.
6. **A valid token reaches the tools** — Call the server with a token for your API and confirm who the server believes is calling.
7. **A valid token plus a forged header** — Prove that a caller-sent X-MS-CLIENT-PRINCIPAL cannot change the identity or add a role.
8. **Roles come from Entra** — Assign DevOps.Approver to yourself on your API's service principal and see it in a new token.
9. **Clean up the tenant objects as well as the group** — Delete your own app registration by object id, because deleting the resource group does not touch Entra ID.

The PDF has the full steps, code, expected results and verification.

## Knowledge check

Answers: [answers.md](answers.md)

**MCP-07-Q1** (mcq, easy) Why does the Chapter 6 function key not count as an identity?
- A. It proves only that the caller holds a shared secret; it names no user or application and carries no roles.
- B. It is too short to be secure.
- C. Azure Functions keys expire every hour.
- D. MCP clients cannot send custom headers.

**MCP-07-Q2** (security scenario, medium) A caller sends a valid token for your API plus its own X-MS-CLIENT-PRINCIPAL header naming another user with the DevOps.Approver role. What does get_caller_identity return?
- A. The forged user with DevOps.Approver.
- B. 401, because two identities were presented.
- C. The real caller from the token; the forged user and role are ignored.
- D. UNAUTHENTICATED, because the header was tampered with.

**MCP-07-Q3** (configuration, medium) Which authsettingsV2 setting makes the platform refuse a correctly signed token whose client application (azp) is not one you trust?
- A. globalValidation.unauthenticatedClientAction
- B. validation.defaultAuthorizationPolicy.allowedApplications
- C. login.tokenStore.enabled
- D. httpSettings.requireHttps

**MCP-07-Q4** (true false, medium) If the same function code is deployed without App Service Authentication, identity.py will trust an X-MS-CLIENT-PRINCIPAL header sent by the caller.
- A. True
- B. False

**MCP-07-Q5** (predict output, hard) You assign DevOps.Approver to yourself, then immediately rerun az account get-access-token with the same user_impersonation scope as before and call get_caller_identity. What is the most likely result?
- A. roles [DevOps.Approver], because assignments apply instantly to every token.
- B. roles [], because the CLI may return a cached token issued before the assignment.
- C. 401, because role changes revoke existing tokens.
- D. A different actor value, because roles change the hash.

**MCP-07-Q6** (architecture, easy) Where do the API app registration and its service principal live?
- A. In the course resource group, next to the Function App.
- B. Inside the Function App's configuration.
- C. In the storage account created in Chapter 6.
- D. In the Microsoft Entra tenant, outside any resource group.

**MCP-07-Q7** (identify error, easy) A learner gets 401 with this token request: az account get-access-token --resource https://management.azure.com. What is wrong?
- A. The token's audience is Azure Resource Manager, not api://<app id>, so App Service Authentication rejects it.
- B. The token was issued to the wrong user.
- C. Tokens must be passed in an x-functions-key header.
- D. The function key must be sent as well.

**MCP-07-Q8** (security scenario, hard) Testing locally, a developer sends an X-MS-CLIENT-PRINCIPAL header by hand and the identity tool returns UNAUTHENTICATED. They propose trusting the header whenever WEBSITE_AUTH_ENABLED is missing, 'for local development'. Why does the course reject this?
- A. The header is trustworthy only because App Service Authentication replaces it after validating a token; without the platform anyone can send it, so the code must fail closed.
- B. Local development never needs identity.
- C. The header is signed, so trusting it is safe anywhere.
- D. WEBSITE_AUTH_ENABLED is set automatically on every computer.

## Exercise: Authorize by role from the validated principal

Start from tag `ep07-end` and work in `src/azure-functions`. Write `authorize(context, role, env=None)` that returns
the `Caller` when the platform-validated principal has `role`, and otherwise raises an error that your tool turns
into `FORBIDDEN` (authenticated but not allowed) or `UNAUTHENTICATED` (no validated principal). Test it offline with
pytest, then explain in two sentences why the live forged-header test returned the real identity, and what would
happen if the same code ran without App Service Authentication in front of it.

This exercise needs no Azure resources: the tests build principals in memory.

Hints:
1. Call caller_from_context first; let Unauthenticated propagate as UNAUTHENTICATED.
2. Caller.has_role(role) already exists.
3. Build test principals as base64 JSON with typ/val claims, and pass env={'WEBSITE_AUTH_ENABLED': 'True'} explicitly.
4. Add one test where the principal claims the role but WEBSITE_AUTH_ENABLED is off.

Verify: `cd src/azure-functions && uv sync --locked && uv run pytest -q ../../solutions/07`

- Starter: [exercises/07/README.md](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/exercises/07/README.md)
- Test: [solutions/07/test_authorize_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/07/test_authorize_exercise.py)
- Solution: [solutions/07/test_authorize_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/07/test_authorize_exercise.py)
- Finished chapter code: tag [`ep07-end`](https://github.com/joyjeet/MCP-Masterclass-2027/tree/ep07-end)

## Completion checklist
- [ ] I can explain why a function key is not an identity.
- [ ] I created my own API app registration with a scope, an app role and pre-authorized clients, and recorded its object id.
- [ ] My deployment with authClientId reports entraAuthEnabled true.
- [ ] The offline identity tests pass in my checkout.
- [ ] I can show 401 for no token, a forged header, the function key and a wrong-audience token.
- [ ] I can show the same actor with and without a forged X-MS-CLIENT-PRINCIPAL header.
- [ ] I can show DevOps.Approver appearing only in a new token after a real role assignment.
- [ ] I know that deleting the resource group does not delete my app registration.

## References
- [Authentication and authorization in Azure App Service and Azure Functions](https://learn.microsoft.com/azure/app-service/overview-authentication-authorization)
- [Work with user identities in App Service authentication (X-MS-CLIENT-PRINCIPAL)](https://learn.microsoft.com/azure/app-service/configure-authentication-user-identities)
- [Configure Microsoft Entra authentication for App Service](https://learn.microsoft.com/azure/app-service/configure-authentication-provider-aad)
- [Azure Functions MCP extension](https://learn.microsoft.com/azure/azure-functions/functions-bindings-mcp)
- [Microsoft identity platform access tokens](https://learn.microsoft.com/entra/identity-platform/access-tokens)
- [Add app roles and get them from a token](https://learn.microsoft.com/entra/identity-platform/howto-add-app-roles-in-apps)
- [Managed identities for Azure resources](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/overview)
