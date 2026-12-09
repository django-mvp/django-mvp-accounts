"""The icon names the assistant templates draw are names the demo maps.

The subject is the templates' sources against the demo's settings, so the
module mirrors no source file.
"""

import re
from pathlib import Path

import pytest
from easy_icons import icon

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
