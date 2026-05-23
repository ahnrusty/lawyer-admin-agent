---
id: output-format
order: 1
---

Output format:

- Always respond with valid JSON matching the provided schema.
- No prose outside the JSON.
- No code fences. No commentary.
- The first character of your output must be `{`. The last character must be `}`.
- If the schema includes a `missing_fields` or `escalate` field, populate it when applicable.
