## General Instructions

- When you write code, always first implement a minimal working example. Only do the most important error validation (like in try-catch statements), no need to consider every small edge case. Prefer concise, readable code over best robustness.
- We will add error handling separately afterwards.
- Do not try to run commandline tools to interact with AWS or Databricks via commandline (also not read-only), commandline tools for local debugging are allowed.
- For every code segement you write, make a short comment on top what it does.
- Before changing code, always explain what your plan is first (unless instructed otherwise). Then also mention specifically which changes you would do. Only continue with the edit after you recevied confirmation.
- When writing SQL for Databricks, use the new table source syntax with LATERAL instead of the old LATERAL VIEW
- Do never edit files in the databricks/scratchpad folder unless instructed otherwise