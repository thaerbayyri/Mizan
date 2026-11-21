# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

## Claude Code notes

- `AGENTS.md` (imported above) is the shared, agent-neutral source for the architecture, repo layout, commands and team rules. Keep it updated there, not here, so all agents stay consistent.
- The skeleton and contracts are in place but most modules are still stubs. Only the Makefile targets listed as working in `AGENTS.md` run; the rest exit 1 until their owner implements them. `pytest tests/unit/test_contracts.py` is the current test suite.
- Each file in `plan/tasks/phase*/` embeds a full prompt for one task, including its "Files you own" list and verify commands. When the user says they are working on a task like "P2-E", read that file first and respect its ownership list.
- Docs are Arabic; reply to the user in the language they use, but write code, identifiers and commit messages in English.
