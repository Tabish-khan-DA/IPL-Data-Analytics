# Agent Rules — IPL Data Analytics

These rules are mandatory and override any conflicting project guidance.

## 1. Source of truth and working process

- GitHub repository `Tabish-khan-DA/IPL-Data-Analytics`, branch `main`, is the only source of truth for project code, configuration, documentation, tests, and structure.
- The user's laptop is for pulling, inspecting, and running the project only. Do not ask the user to edit files, create branches, stash, back up, or push code.
- For every requested change: inspect the current GitHub tree and relevant files; make the change directly on GitHub `main`; verify the resulting files and commit; then give the user the exact pull and run/test commands.
- Never claim a GitHub change has changed the local laptop. Never use destructive local Git commands.
- Do not make unrelated changes or ask for context already recorded here.

## 2. Reset boundary

The old IPL implementation has been retired. Preserve only:
- The established directory layout and file locations as a maintainable system-design example.
- The Streamlit presentation shell: visual theme, page layout, navigation, and reusable presentation components.

Do not restore old Cricsheet code, old API code, old databases, old derived datasets, old cleaning/feature-engineering logic, or old analytics. The new data provider is Sportradar Cricket API.

The current application must remain data-free until a new Sportradar integration is explicitly implemented and verified. No old data access or refresh code may be imported by Streamlit.

## 3. Sportradar requirements

- Use only the Sportradar Cricket API for the new provider unless the user explicitly changes this decision.
- Never invent endpoint paths, response fields, competition coverage, historical availability, rate limits, or account entitlements. Verify them against the user's actual product documentation and subscription before implementation.
- Keep API credentials out of Git. Use environment variables or local secret configuration.
- Preserve complete available provider responses in an immutable raw layer before deriving curated data.
- Document endpoints, response structures, identifiers, pagination, coverage, rate limits, refresh cadence, and known gaps.
- Never claim completeness without validation against the subscription's actual coverage.

## 4. Engineering, comments, and documentation

- Preserve modular architecture and separation of concerns: presentation, API client, ingestion, validation, transformation, persistence, and analysis must remain separate.
- Every new or modified source file must have a module docstring explaining its responsibility.
- Every reusable function and class must have a useful docstring. Add type hints to reusable interfaces.
- Comments must explain non-obvious decisions, assumptions, provider quirks, edge cases, and transformations; do not add comments that merely repeat code.
- Document architecture, data flow/lineage, setup, configuration, commands, endpoints, schemas, and important fields.
- Update documentation in the same change as the implementation.
- Add tests for API handling, parsing, validation, transformations, persistence, and failure cases as those components are introduced.
- Do not claim tests or implementation have been verified unless the relevant checks were actually run.

## 5. Streamlit boundary

- Streamlit contains presentation and user interaction only.
- Do not perform API calls, raw payload parsing, expensive transformations, or database writes in page-rendering code.
- UI pages may display empty states until the new data layer is ready.
- Preserve the existing visual design and reusable UI components unless the user explicitly asks for a design change.

## 6. Change discipline

- Inspect dependencies before edits.
- Make only the requested change.
- Verify imports, references, paths, and the final GitHub tree after edits.
- Report exactly what changed, what was retained, what was removed, what was verified, and what remains unverified.
- Never overwrite or discard local user work.
