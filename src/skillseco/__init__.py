"""SkillsEco — AI skills ecosystem management.

Core idea: skills should self-organize, continuously evolve, and emerge —
like an ecosystem. Every skill has its own niche.
"""
from .ledger import Ledger
from .policy import evaluate
from .registry import Skill, load_overlay, load_sequences, scan
from .selector import select

__version__ = "0.3.0.dev1"
__all__ = ["Ledger", "Skill", "load_overlay", "load_sequences", "scan",
           "select", "evaluate", "__version__"]
