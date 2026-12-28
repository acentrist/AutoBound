"""Check the guide tree, local section links and documented entry points."""
import ast
import re
import unittest
from importlib.util import find_spec
from urllib.parse import unquote

from autobound.cli import COMMANDS
from autobound.workspace import PROJECT


def headings(text):
    """The guides use unique, plain Markdown headings for section links."""
    for title in re.findall(r"^#{1,6} (.+)$", text, re.M):
        yield re.sub(r"[^\w\s-]", "", title.strip().lower()).replace(" ", "-")


class Documentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = PROJECT / "README.md"
        files = [cls.readme, *(PROJECT / "docs").rglob("*.md")]
        cls.guides = {p: p.read_text(encoding="utf8") for p in files}

    def test_local_links_and_sections(self):
        sections = {}
        for guide, text in self.guides.items():
            for link in re.findall(r"\]\(([^)\s]+)\)", text):
                if link.startswith(("https://", "http://")):
                    continue
                path, _, fragment = unquote(link).partition("#")
                target = (guide.parent / path).resolve() if path else guide
                with self.subTest(guide=guide.relative_to(PROJECT), link=link):
                    self.assertTrue(target.is_relative_to(PROJECT) and target.exists(), target)
                    if fragment:
                        if target not in sections:
                            sections[target] = set(headings(target.read_text(encoding="utf8")))
                        self.assertIn(fragment, sections[target])

    def test_every_guide_is_reachable_from_the_readme(self):
        pending = [self.readme]
        seen = set()
        while pending:
            page = pending.pop()
            if page in seen:
                continue
            seen.add(page)
            for path in re.findall(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)", self.guides[page]):
                if "://" not in path:
                    target = (page.parent / unquote(path)).resolve()
                    if target in self.guides:
                        pending.append(target)
        self.assertEqual(set(self.guides) - seen, set())

    def test_launcher_examples_use_current_switches(self):
        script = (PROJECT / "scripts/Watch.ps1").read_text(encoding="utf8")
        parameters = script.split("\nparam(", 1)[1].split("\n)", 1)[0]
        switches = set(re.findall(r"\$(\w+)", parameters))
        for guide, text in self.guides.items():
            for args in re.findall(r"AutoBound\.cmd ([^`\n]+)", text):
                used = set(re.findall(r"(?:^|\s)-(\w+)", args))
                with self.subTest(guide=guide.name, args=args):
                    self.assertFalse(used - switches, used - switches)
                    self.assertFalse({"Speed", "Normal"} <= used)
                    if "RunDir" in used:
                        self.assertIn("AssembleOnly", used)

    def test_development_commands(self):
        for guide, text in self.guides.items():
            for command in re.findall(r"-m autobound ([\w-]+)", text):
                if command != "--help":
                    self.assertIn(command.replace("-", "_"), COMMANDS)
            for command in re.findall(r'python[^\n"]* -c "([^"]+)"', text):
                for node in ast.walk(ast.parse(command)):
                    if isinstance(node, ast.ImportFrom):
                        self.assertIsNotNone(find_spec(node.module), (guide.name, node.module))
                    elif isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertIsNotNone(find_spec(alias.name), (guide.name, alias.name))
            self.assertNotRegex(text, r"python(?: -B)?(?: -X utf8)? (?:\.\\)?[a-z_]+\.py\b")
