"""The Higgsfield skill leaves ordinary picture and video requests to the agent's own models and copies commands an agent can run."""
from __future__ import annotations

import json
import re
import subprocess
import unittest
from pathlib import Path

SKILL = (Path(__file__).resolve().parents[1] / "skills" / "clawpod-higgsfield" / "SKILL.md").read_text(encoding="utf-8")


class HiggsfieldSkillTests(unittest.TestCase):
    def test_description_names_the_jobs_and_leaves_plain_ones_to_the_agent(self) -> None:
        description = re.search(r'^description: "(.*)"$', SKILL, re.M)[1]
        for job in ("UGC", "short dramas", "dubbing", "Kling", "Higgsfield"):
            self.assertIn(job, description)
        self.assertIn("For one plain picture or clip use image_generate or video_generate", description)

    def test_command_blocks_are_valid_shell(self) -> None:
        blocks = re.findall(r"```bash\n(.*?)```", SKILL, re.S)
        self.assertGreater(len(blocks), 6)
        for block in blocks:
            for arguments in re.findall(r"--args '(.*?)'", block):
                json.loads(arguments)
            script = re.sub(r"<[\w ]+>", "ID", block)
            run = subprocess.run(["sh", "-n"], input=script, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, f"{block}\n{run.stderr}")


if __name__ == "__main__":
    unittest.main()
