from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parent.parent
MIN_CONTRAST = 4.5
PAGE = """# Forside

[Krav](#paragraf-1){ .md-button .md-button--primary } [Vejledning](#paragraf-1){ .md-button }

### § 1 {#paragraf-1}

| Rum | Areal |
| --- | --- |
| Bad | 5 m² |
"""
PARTS = {
    "title": ".md-header__title .md-ellipsis",
    "search button": ".md-search__button",
    "table header": ".md-typeset th",
    "paragraph heading": "#paragraf-1",
    "button": ".md-button:not(.md-button--primary)",
    "primary button": ".md-button--primary",
}
CONTRAST = """element => {
  const context = new OffscreenCanvas(1, 1).getContext("2d", { willReadFrequently: true });
  const paint = color => { context.fillStyle = color; context.fillRect(0, 0, 1, 1); };
  const luminance = () => [...context.getImageData(0, 0, 1, 1).data].slice(0, 3)
    .map(value => value / 255)
    .map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4)
    .reduce((sum, value, index) => sum + value * [0.2126, 0.7152, 0.0722][index], 0);
  const backgrounds = [];
  for (let node = element; node; node = node.parentElement) backgrounds.unshift(getComputedStyle(node).backgroundColor);
  ["white", ...backgrounds].forEach(paint);
  const background = luminance();
  paint(getComputedStyle(element).color);
  const text = luminance();
  return (Math.max(text, background) + 0.05) / (Math.min(text, background) + 0.05);
}"""


class DarkModeContrastTest(unittest.TestCase):
    def test_text_is_readable_in_dark_mode(self) -> None:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        shutil.copytree(REPO / "overrides", root / "overrides")
        config = (REPO / "zensical.toml").read_text(encoding="utf-8")
        (root / "zensical.toml").write_text(re.sub(r"(?ms)^nav = \[$.*?^\]$\n", "", config), encoding="utf-8")
        for theme_dir in ("assets", "stylesheets"):
            shutil.copytree(REPO / "docs" / theme_dir, root / "docs" / theme_dir)
        (root / "docs" / "index.md").write_text(PAGE, encoding="utf-8")
        subprocess.run(
            ["uv", "run", "zensical", "build", "--strict"],
            cwd=root,
            check=True,
            timeout=300,
            env={**os.environ, "UV_PROJECT": str(REPO)},
        )

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
            page = browser.new_page()
            page.goto((root / "site" / "index.html").as_uri())
            page.add_style_tag(content="* { transition: none !important; }")
            page.get_by_title("Switch to dark mode").click()
            page.wait_for_selector('body[data-md-color-scheme="slate"]')
            for part, selector in PARTS.items():
                with self.subTest(part):
                    self.assertGreaterEqual(page.locator(selector).first.evaluate(CONTRAST), MIN_CONTRAST)
            browser.close()


if __name__ == "__main__":
    unittest.main()
