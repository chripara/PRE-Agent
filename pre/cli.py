# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Command line entry point.
# Build:         main(argv): subcommands run, health.
#                PreError -> JSON error on stdout, exit 1.
# Contract:      pre run TEXT [--ssa KEY=VAL] [--config PATH] -> output JSON; pre health -> status JSON.
# Pattern:       Thin argparse handler.
# Collaborates:  pipeline.py, health.py.
# Tests:         tests/test_cli.py
# Assumptions:   Q-5.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E11-S02 - Golden regeneration
# Purpose:       Golden subcommands.
# Build:         pre golden regenerate | diff | approve.
# Contract:      regenerate writes candidates only; approve replaces baseline.
# Pattern:       Thin handler.
# Collaborates:  eval/golden.py.
# Tests:         tests/eval/test_golden.py
# Assumptions:   A-14.
# <<< STORY-GUIDE


def main(argv=None):
    raise NotImplementedError("US-PRE-BASE-S00")
