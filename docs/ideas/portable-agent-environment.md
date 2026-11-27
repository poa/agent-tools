# Portable agent environment

Status: open
Date: 2026-11-17

## Context

I use several workstations to work with agents. I want this repository and setup
scripts to make deploying my agent environment simple and repeatable.

## Intended scope

- A configurable list of agents: Codex, Claude, OpenCode, and KiloCode initially.
- A list of plugins and skills used by those agents.
- Setup of the selected plugins and skills for each agent.
- Custom options for each agent.
- Support for adding other agents in the future.

## Platforms

- Windows with Git Bash.
- Windows with WSL.
- Linux.

## Questions to explore

- Should setup install agents themselves or configure agents already installed?
- Which settings should be shared, and which should vary by workstation?
- Which plugins and skills are needed, and which agents support each one?
- How should setup handle existing configuration, updates, and removed items?
- How should credentials and machine-specific paths be supplied?
- What is the smallest useful first version, and how will we verify it works?

## Next step

Use the grilling skill to challenge the scope and assumptions before choosing a
design or writing setup scripts.
