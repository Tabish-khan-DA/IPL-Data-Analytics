# AGENTS.md — IPL Data Analytics

## 1. Project purpose
Build one maintainable IPL cricket analytics platform with two independent end-user applications:
- Streamlit: interactive analytical application.
- Tableau: business-intelligence dashboards and workbooks.

Both applications must use the same governed, validated data and shared metric definitions.

## 2. Non-negotiable repository workflow
- GitHub repository `Tabish-khan-DA/IPL-Data-Analytics`, branch `main`, is the single source of truth.
- Inspect the current GitHub state before every change.
- Make requested repository changes directly on GitHub `main`; do not claim that GitHub changes update a local clone.
- Never make unrequested changes, delete user work, or perform destructive operations without explicit instruction.
- After each implementation, verify the resulting branch head and repository tree before reporting completion.
- Give exact pull, run, and test instructions only after verifying the committed state.

## 3. Architecture principles
- Keep responsibilities separate and modules cohesive.
- Streamlit and Tableau are separate applications; neither should own shared business logic.
- Put reusable ingestion, transformation, data-access, and analytical logic in shared platform modules.
- Avoid duplicated KPI definitions. Maintain shared, documented metric definitions.
- Prefer simple, maintainable architecture over premature abstraction or unnecessary services.
- Keep provider-specific code behind the connector boundary.

## 4. Data provider
- Cricsheet is the selected source for IPL match data.
- Use Cricsheet's official IPL JSON archive: https://cricsheet.org/downloads/ipl_json.zip.
- Preserve the original ZIP archive and every file included in it. Do not filter or discard source fields, nested objects, arrays, optional attributes, or source metadata.
- Validate downloaded files without rewriting or reducing the source JSON. Any later analytical tables must be derived without losing the original source files.
- Retain Cricsheet attribution and licence notices. Check current licence terms before redistributing data or derived databases.
- Do not reintroduce Sportradar integration unless the user explicitly changes the provider decision.

## 5. Data workflow and notebooks
- Keep exactly one top-level `notebooks/` folder. Do not create subfolders inside it unless explicitly requested.
- Notebooks are the user's workspace for exploration, data profiling, cleaning, validation, feature engineering, and analysis.
- Do not decide or silently apply data-cleaning rules without inspecting the actual data and documenting the rationale.
- Treat notebook findings as exploratory until validated.
- Move stable, repeatable transformations into tested production pipeline modules only after their rules are agreed and validated.
- Keep data stages conceptually separate: raw, staging, cleaned, and curated.
- Project datasets, database artifacts, notebook outputs, and other materials required to inspect or reproduce the work should be included in GitHub as part of the project, subject to documented licensing, provider terms, privacy, and repository-size constraints. Do not silently leave required project artifacts only on a local machine.

## 6. Application boundaries
- Streamlit-specific pages, UI components, assets, and app services belong under `apps/streamlit/`.
- Tableau workbooks, published data-source assets, dashboards, documentation, and deployment material belong under `apps/tableau/`.
- Keep shared calculations and semantic definitions outside both application folders.

## 7. Code quality
- Use clear names, small focused modules, and explicit interfaces.
- Add useful comments for non-obvious logic and docstrings for public modules, classes, and functions.
- Avoid comments that merely repeat the code.
- Keep configuration separate from source code.
- Read secrets from environment variables; never hard-code credentials.
- Add automated tests for important transformations, data contracts, database behavior, and shared metrics.

## 8. Documentation
- Update README and relevant docs when architecture, setup, data contracts, or behavior changes.
- Record important architectural choices and their rationale under `docs/decisions/`.
- Document source fields, types, quality expectations, and transformation rules.
- Clearly distinguish verified behavior from assumptions and pending decisions.

## 9. Change discipline
- Implement only the scope explicitly approved by the user.
- Do not invent datasets, API capabilities, cleaning rules, or analytical results.
- Do not add production code merely to populate the initial folder structure.
- Keep this file current when project-wide non-negotiable rules change.

## 10. Mandatory code and notebook documentation rules
- Whenever code is written or modified, include meaningful comments that explain its purpose, important logic, assumptions, and non-obvious decisions.
- Add docstrings to public modules, classes, and functions.
- Do not add meaningless comments that simply restate individual lines; comments must help another person understand and maintain the project.
- Every notebook must use Markdown cells to explain its objective, context, workflow, key steps, findings, and conclusions.
- Notebook code cells must include meaningful comments explaining important operations, cleaning choices, assumptions, and transformations.
- A notebook must be understandable to someone who downloads the repository without needing a separate verbal explanation.
- Keep notebook outputs and execution state suitable for a clear, reproducible project review.

## 11. GitHub completeness and public reproducibility
- The GitHub repository is the complete, public-facing project record and the single source of truth.
- Commit all project materials needed for another person to inspect, understand, reproduce, and run the project: source code, notebooks, Markdown documentation, configuration templates, tests, SQL, scripts, Tableau workbooks/data-source assets where shareable, and datasets or sample data used by the project where licensing and size permit.
- Do not leave essential project work only on a local machine. When project work is completed and approved, include the relevant deliverables in GitHub.
- Keep the repository organized so a person who clones or downloads it can understand the project structure, setup, data provenance, and how to reproduce the work.
- Include data source attribution, licensing/usage notes, and download or setup instructions where applicable.
- If a required artifact cannot be committed because of size, licensing, provider terms, or another technical restriction, explain the limitation and document a reproducible way to obtain or generate it. Do not silently omit it.
- The current project is intended to read from a publicly accessible cricket data API; no API key, password, or access token is currently expected. Do not invent credential requirements or add credential-handling complexity without verifying that the selected API actually requires it. If that changes, explain the requirement and obtain approval before changing the project. Never publish any private credential if one is introduced later.
- Before uploading third-party datasets or provider responses, check applicable licensing, API terms, redistribution rights, privacy requirements, and repository size constraints. Public reproducibility does not override those restrictions.

## 12. User authorization and evolving rules
- Do not make changes the user has not explicitly requested or approved. Do not expand the scope, refactor unrelated areas, rename or delete files, or add extra features without permission.
- The user may add or revise project rules over time. When the user explicitly gives a new project-wide rule, update this `AGENTS.md` while preserving existing rules unless the user instructs otherwise.
- Treat the latest approved `AGENTS.md` on GitHub `main` as the governing project instruction set.

## 13. GitHub-to-laptop synchronization
- GitHub `main` is the authoritative source of truth. The local laptop copy must be made to match the verified GitHub `main` state when the user asks to pull/synchronize.
- When the user asks to pull the latest project from GitHub, provide one single command that fetches `origin/main`, hard-resets the current local branch to it, and removes local untracked and ignored files so the working tree matches GitHub:
  `git fetch origin && git reset --hard origin/main && git clean -ffdx`
- This synchronization command is intentionally destructive: it discards local tracked changes and deletes untracked and ignored files. Make that consequence clear before asking the user to run it; do not substitute a normal `git pull` that can leave the laptop different from GitHub.
- Do not claim synchronization has happened on the laptop until the user has run the command and confirmed its result. GitHub-side changes alone never update the local copy.
- If the repository's default branch or remote name is verified to differ from `main` or `origin`, adapt the command to the verified values rather than guessing.
