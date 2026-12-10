"""Keep the README, changelog and package metadata consistent with the code."""

import re
import shlex
from pathlib import Path

import pytest
from docopt import docopt

import finary_uapi
from finary_uapi.__main__ import USAGE

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def project_version() -> str:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"$', pyproject, re.MULTILINE)
    assert match, "pyproject.toml has no version"
    return match.group(1)


def readme_commands() -> list[list[str]]:
    blocks = re.findall(r"```sh\n(.*?)```", README, re.DOTALL)
    lines = [line for block in blocks for line in block.splitlines()]
    return [
        shlex.split(line)[3:]
        for line in lines
        if line.startswith("python -m finary_uapi ") and "--help" not in line
    ]


def test_version_is_consistent() -> None:
    version = project_version()
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert finary_uapi.__version__ == version
    assert f"/v{version}/finary_uapi-{version}-py3-none-any.whl" in README
    assert re.search(rf"^## {re.escape(version)}$", changelog, re.MULTILINE)


def test_readme_has_command_examples() -> None:
    assert len(readme_commands()) >= 10


@pytest.mark.parametrize("argv", readme_commands(), ids=" ".join)
def test_readme_examples_match_cli_grammar(argv: list[str]) -> None:
    docopt(USAGE, argv=argv)
