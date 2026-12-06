---
name: test-driven-development
description: Use when implementing any feature or bugfix, before writing implementation code
---

# Test-driven development

Write the test first, watch it fail on its assertion, then write the code that passes it.

- **A new name gets an empty skeleton first.** Real signature, no logic. The test then fails on its assertion. A test that dies on an import, an undefined name or a collection error has measured nothing.
- **Name the wrong implementation a test would catch before writing it.** Then name a rewrite that keeps the behaviour: a test that rewrite breaks is pinning the implementation.
- **No behaviour, no test.** A static string, a constant or a config value has nothing that could be wrong in more than one way. Write no test for it, run the existing suite, and say why there is no new test.
- **Take every slow or manual baseline before the first edit, and save its output.** Once you edit, the pre-change behaviour is gone.
- **Finish on the project's whole suite, not only your test file.** Report any failure by name, including one you did not cause.
