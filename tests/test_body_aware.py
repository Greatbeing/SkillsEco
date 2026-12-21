"""Body-aware retrieval (Experiment 003): combined metadata+body scoring."""
import unittest

from skillseco.registry import Skill
from skillseco.selector import TfidfEmbedder, select


def skill(name, desc, body):
    return Skill(name=name, path=f"/{name}", description=desc,
                 trigger_description=desc, triggers=desc.split(),
                 role="analyze", chars=len(body), body=body)


POP = [
    skill("alpha", "general helper for tasks",
          "# Alpha\n## Quantum flux calibration\nAlign the quantum flux "
          "capacitor using harmonic resonance sweeps and phase locking."),
    skill("beta", "general helper for tasks",
          "# Beta\n## Sourdough starter feeding\nFeed the starter with "
          "flour and water, watch for bubbles and doubling."),
    skill("gamma", "general helper for tasks",
          "# Gamma\n## Bicycle chain lubrication\nDegrease the chain, "
          "apply lubricant to each roller link."),
]
TASK = "Help me with the following: quantum flux calibration harmonic resonance"


class BodyAware(unittest.TestCase):
    def test_body_signal_finds_skill_metadata_cannot(self):
        r = select(TASK, POP, embedder=TfidfEmbedder(), exploration_rate=0)
        self.assertTrue(r["body_aware"])
        self.assertEqual(r["composition"][0]["skill"], "alpha")

    def test_no_body_aware_restores_metadata_only(self):
        r = select(TASK, POP, embedder=TfidfEmbedder(), exploration_rate=0,
                   body_aware=False)
        self.assertFalse(r["body_aware"])

    def test_body_not_serialized(self):
        self.assertNotIn("body", POP[0].to_dict())


if __name__ == "__main__":
    unittest.main()
