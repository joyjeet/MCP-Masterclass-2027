# Exercise 07: authorize by role, from the validated principal only

**Goal:** add role-based authorization without trusting anything the caller can set.

1. Start from tag `ep07-end`. `cd src/azure-functions && uv sync --locked`.
2. Write `authorize(context, role, env=None)` that returns the `Caller` when the platform-validated principal has `role`, and
   otherwise raises an error that your tool turns into the contract error `FORBIDDEN` (authenticated but not allowed) or
   `UNAUTHENTICATED` (no validated principal).
3. Test it offline with pytest:
   - a validated principal **with** `DevOps.Approver` is allowed;
   - a validated principal **without** the role gets `FORBIDDEN`;
   - a principal claiming the role while App Service Authentication is **off** gets `UNAUTHENTICATED`;
   - roles sent as tool **arguments** or in other headers (`X-Roles`, `X-User`) are ignored;
   - the error text never contains the caller's object id or tenant id.
4. Explain in two sentences why the live forged-header test in this episode returned the real identity, and what would happen
   if the same code ran **without** App Service Authentication in front of it.

Solution: `solutions/07/` (tested offline).
