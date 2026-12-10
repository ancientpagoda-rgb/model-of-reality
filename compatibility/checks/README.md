# Check modules

Add one focused module per check family. Each module must:

1. Define its inputs and prerequisites.
2. Return a structured result with pass/fail/skipped/blocked/not-applicable status.
3. Capture environment and version information.
4. Preserve evidence and error details.
5. Include positive and negative tests.

Do not execute candidate software from the registry as part of ordinary unit tests.
