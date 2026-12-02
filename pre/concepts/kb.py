# >>> STORY-GUIDE  US-PRE-E13-S01 - Concept/entity ontology
# Purpose:       Load the versioned offline knowledge base.
# Build:         Concept dataclass.
#                load_kb(path) -> KnowledgeBase(kb_version, concepts, alias_index).
#                Reject duplicate canonical_id or alias.
# Contract:      load_kb(path) -> KnowledgeBase; lookup(alias) -> Concept | None.
# Pattern:       Loader returning frozen dataclasses.
# Collaborates:  concepts/resolver.py, eval/entity_check.py.
# Tests:         tests/concepts/test_kb.py
# Assumptions:   A-18, Q-6.
# <<< STORY-GUIDE


def load_kb(path):
    raise NotImplementedError("US-PRE-E13-S01")
