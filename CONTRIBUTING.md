# Contributing to Agent Company

Thank you for helping improve `agent-company`!

## Adding or Editing an Agent Role
1. Edit or create a role file under `core/agents/<department>/<role>.md` (or in `packs/<pack>/agents/`).
2. Keep instructions concise and actionable; include clear ownership boundaries.
3. Set `reasoning_tier` (`light` | `medium` | `high`) and `tools_profile` (`read_only` | `write` | `full`).

## Adding a Shared Skill (SOP)
1. Create `core/skills/<skill-name>/SKILL.md` with YAML `name` and third-person `description`.
2. Keep `SKILL.md` focused so progressive disclosure stays token-efficient.

## Before Opening a PR
Run the full local verification suite:

```bash
python scripts/sync.py
python scripts/sync.py --check
python scripts/validate.py
python -m unittest discover -s tests -v
python evals/routing_evals.py
```
