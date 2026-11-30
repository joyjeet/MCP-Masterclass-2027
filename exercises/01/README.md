# Exercise 1 — Find official code samples through MCP

You used `microsoft_docs_search` in the lesson. The Microsoft Learn MCP server offers a second search tool,
`microsoft_code_sample_search`, with an optional `language` input.

1. Using either Copilot chat or the SDK client from `src/python-client`, call `microsoft_code_sample_search` with
   `query = "Azure Functions MCP tool trigger"` and `language = "python"`.
2. Print how many samples came back, and the link of each one.
3. **Check, don't assume:** count the `language` value of every returned sample. Did the filter return only Python?
4. Write one sentence on what that tells you about relying on a tool's optional parameters.

A tested solution is in `solutions/01/`. Try it yourself first.
