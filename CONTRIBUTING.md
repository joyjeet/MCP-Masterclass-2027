# Contributing

Thanks for helping learners. Issues and pull requests are welcome for bugs, unclear steps and broken links.

- Keep the course **reproducible**: pin versions, update lock files, and run the tests in the episode README.
- Evidence files under `episodes/*/evidence/` are real captured runs. Regenerate them with `scripts/capture/epNN*.sh`. Never edit them by hand.
- Never add credentials, real company data, or output you did not actually produce.
- Pull requests run offline CI only. No cloud resources are created by CI.
- Published tags (`epNN-start`, `epNN-end`) are never moved. Corrections get a new tag (for example `ep03-end-r1`) and a CHANGELOG entry.
- By contributing you agree your contribution is licensed under the repository's licenses (MIT for code, CC BY 4.0 for text).
