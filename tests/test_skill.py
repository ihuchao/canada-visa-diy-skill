"""Skill structure and repository markdown checks for CI."""
from pathlib import Path
import re
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/canada-visa-diy"


def test_skill_manifest():
    body = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"\A---\n(.+?)\n---\n", body, re.DOTALL)
    assert match
    data = yaml.safe_load(match[1])
    assert data["name"] == SKILL.name and len(data["description"]) <= 256
    assert all((SKILL / directory).is_dir() for directory in ("assets", "references", "scripts"))
    config = yaml.safe_load((SKILL / "agents/openai.yaml").read_text(encoding="utf-8"))
    assert "$canada-visa-diy" in config["interface"]["default_prompt"]


def test_public_markdown_links_and_workflow_yaml():
    files = (ROOT / "PUBLIC_FILES").read_text(encoding="utf-8").splitlines()
    for name in files:
        path = ROOT / name
        assert path.is_file()
        if path.suffix == ".md":
            text = path.read_text(encoding="utf-8")
            assert sum(line.startswith(chr(96) * 3) for line in text.splitlines()) % 2 == 0
            for link in re.findall(r"\]\(([^ )]+)\)", text):
                url = urlsplit(link)
                if not url.scheme and url.path:
                    assert (path.parent / url.path).exists(), (name, url.path)
        if path.suffix in {".yml", ".yaml"}:
            assert isinstance(yaml.safe_load(path.read_text(encoding="utf-8")), dict)
