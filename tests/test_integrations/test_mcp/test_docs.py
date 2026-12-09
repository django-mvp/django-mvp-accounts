"""The icon names the assistant templates draw are names the demo maps.

The subject is the templates' sources against the demo's settings, so the
module mirrors no source file.
"""

import ast
import re
from pathlib import Path

import pytest
from django.template.loader import get_template
from easy_icons import icon
from mvp.menus import AccountCenterMenu

import mvp_accounts.integrations.mcp as mcp_app
from demo import settings as demo_settings

TEMPLATES = Path(mcp_app.__file__).parent / "templates"
LITERAL_NAME = re.compile(r'(?:<c-icon\s+name|\bicon)="([\w-]+)"')
DOCUMENTED = ("assistant", "plug", "tools", "published", "local-agent", "disconnect")


def drawn_names() -> set[str]:
    """Return every icon name written literally in the app's templates."""
    names: set[str] = set()
    for template in TEMPLATES.rglob("*.html"):
        names.update(LITERAL_NAME.findall(template.read_text()))
    return names


class TestIconNames:
    def test_the_templates_draw_at_least_one_name(self) -> None:
        assert drawn_names()

    @pytest.mark.parametrize("name", sorted(drawn_names()))
    def test_every_name_the_templates_draw_is_mapped(self, name, settings) -> None:
        settings.EASY_ICONS_FAIL_SILENTLY = False

        assert icon(name)

    @pytest.mark.parametrize("name", DOCUMENTED)
    def test_every_documented_name_is_mapped_by_the_demo(self, name) -> None:
        assert name in demo_settings.EASY_ICONS["default"]["icons"]


README = Path(mcp_app.__file__).parents[3] / "README.md"
OVERRIDES = Path(__file__).parents[2] / "templates_mcp_override"
BLOCK = re.compile(r"{%\s*block\s+([\w.]+)")
EXTENDS = re.compile(r'{%\s*extends\s+"([^"]+)"')
COMPONENT = re.compile(r"<c-(mvp_accounts\.[\w.]+)")
EXAMPLES = {
    "row": "Add to every connection row",
    "component": "Use the connection row on your own page",
    "consent": "Add a choice to the consent page",
    "section": "Add a page to the Integrations section",
}


def readme_example(heading: str) -> str:
    """Return the first fenced block under the README heading ``heading``."""
    text = README.read_text()
    after = text.split(f"#### {heading}\n", 1)[1]
    return after.split("```", 2)[1].split("\n", 1)[1]


def package_blocks() -> set[str]:
    """Return the name of every block the app's templates define."""
    names: set[str] = set()
    for template in TEMPLATES.rglob("*.html"):
        names.update(BLOCK.findall(template.read_text()))
    return names


class TestReadmeExamples:
    @pytest.mark.parametrize("key", ["row", "consent"])
    def test_every_block_an_example_fills_exists(self, key) -> None:
        used = set(BLOCK.findall(readme_example(EXAMPLES[key])))

        assert used
        assert used <= package_blocks()

    @pytest.mark.parametrize("key", ["row", "consent"])
    def test_every_template_an_example_extends_is_found(self, key) -> None:
        targets = EXTENDS.findall(readme_example(EXAMPLES[key]))

        assert len(targets) == 1
        assert get_template(targets[0])

    def test_every_component_an_example_uses_exists(self) -> None:
        names = set(COMPONENT.findall(readme_example(EXAMPLES["component"])))

        assert names
        for name in names:
            path = TEMPLATES / "cotton" / (name.replace(".", "/") + ".html")
            assert path.exists(), name

    def test_the_row_example_is_the_one_the_tests_extend(self) -> None:
        shown = readme_example(EXAMPLES["row"])
        path = OVERRIDES / "mvp_accounts/assistant/connection.html"

        assert shown.strip() == path.read_text().strip()

    def test_the_consent_example_is_the_one_the_tests_extend(self) -> None:
        shown = readme_example(EXAMPLES["consent"])
        path = OVERRIDES / "django_mcpz/oauth/authorize.html"

        assert shown.strip() == path.read_text().strip()

    def test_the_section_example_names_a_section_the_menu_has(self) -> None:
        tree = ast.parse(readme_example(EXAMPLES["section"]))
        sections = [
            keyword.value.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            for keyword in node.keywords
            if keyword.arg == "section"
        ]

        assert sections == ["integrations"]
        assert "integrations" in AccountCenterMenu.sections
