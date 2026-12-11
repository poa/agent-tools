#!/usr/bin/env bash
set -euo pipefail

# codex plugin marketplace add https://github.com/Green-PT/honey-for-devs.git
# codex plugin marketplace add https://github.com/svyatov/supermatt.git
# codex plugin marketplace add https://github.com/addyosmani/agent-skills.git
codex plugin marketplace add https://github.com/DietrichGebert/ponytail.git

# codex plugin add supermatt@supermatt
codex plugin add ponytail@ponytail
