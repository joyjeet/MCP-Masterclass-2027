# Chapter 4: answers

**MCP-04-Q1** — A. A prompt

Prompts are user-selected templates. Tools are chosen by the model (with host confirmation); resources are attached as context by the application or the user. In this chapter the user picks `investigate_incident`.


**MCP-04-Q2** — B. In the recorded run the SDK answered Unknown resource: the URI does not match the template (the pinned SDK matches {doc_id} without slashes), so your code did not run.

With the pinned Python SDK (mcp 2.3.0) the URI does not match the template `docs://project/{doc_id}`, so the SDK rejected it with `Unknown resource: docs://project/../../etc/passwd` and Inspector exits 1. Your pattern and allow-list are still needed for identifiers that do match the template, such as `secret-salaries`.


**MCP-04-Q3** — C. File access happens before validation, so a crafted identifier can read or probe files outside the approved set.

The boundary must hold before any file access. Validating after the read means the server has already touched whatever path the input produced, and errors or timings can leak information. The chapter's code checks the pattern, then the allow-list, then path containment, then size.


**MCP-04-Q4** — False

The label is a signal, not an enforcement mechanism; models can still follow injected text. What limits harm is design: no write tools on this server, and a human-issued approval for the only write tool in the course.


**MCP-04-Q5** — D. The server exposes no write tool at all; every tool is read-only.

There is no `create_work_item` on this server, so there is nothing to call. The document is returned unchanged as data. In Chapter 5 the write tool exists, and the planted approval id is refused because approvals are issued only by a human CLI.


**MCP-04-Q6** — B. Skip prompts/list and prompts/get, because the server did not advertise prompts.

`discover` lists prompts only when `capabilities.prompts` is present. Against the C# server in Chapter 5 the same client shows prompts and resources as false and skips those steps.


**MCP-04-Q7** — C. In the function: a template only selects which function runs and does not validate the value, so the code must check the identifier pattern, the allow-list, path containment and the size cap.

The chapter shows that a resource template matches a URI and passes the captured value to your function; it does not validate it. The course server enforces four checks in code: identifier pattern, allow-list (index.json), resolved-path containment and a 16 KiB cap. Traversal attempts were refused in the recorded run.

**MCP-04-Q8** — D. The server in this chapter has no write tools, and the only write (Chapter 5) needs a human-issued approval; the label and prompt wording alone do not stop injection.

Labels and prompt wording can reduce the chance that a model follows injected text, but they are not a boundary. What limits the damage is structural: the read-only tool set here and, for writes, an approval that a model cannot create. The chapter states this distinction explicitly.
