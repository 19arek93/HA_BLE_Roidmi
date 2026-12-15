"""Static consistency tests for the bundled Lovelace card."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT_DIR = ROOT / "custom_components" / "roidmi_cordless_vacuum"
FRONTEND_DIR = COMPONENT_DIR / "frontend"
CARD_JS = FRONTEND_DIR / "ha-roidmi-cordless-vacuum-card.js"
CARD_IMAGE = FRONTEND_DIR / "vacuum.webp"
BRAND_ICON = COMPONENT_DIR / "brand" / "icon.png"


class FrontendCardTests(unittest.TestCase):
    """Check that the bundled card is packaged and versioned consistently."""

    def test_card_assets_exist(self) -> None:
        self.assertTrue(CARD_JS.is_file())
        self.assertTrue(CARD_IMAGE.is_file())
        self.assertGreater(CARD_IMAGE.stat().st_size, 1000)

    def test_brand_icon_is_valid_png(self) -> None:
        self.assertTrue(BRAND_ICON.is_file())
        data = BRAND_ICON.read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
        self.assertEqual((width, height), (256, 256))

    def test_card_version_matches_manifest(self) -> None:
        manifest = json.loads((COMPONENT_DIR / "manifest.json").read_text(encoding="utf-8"))
        card_source = CARD_JS.read_text(encoding="utf-8")
        match = re.search(r'const CARD_VERSION = "([^"]+)";', card_source)
        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(match.group(1), manifest["version"])

    def test_frontend_registration(self) -> None:
        manifest = json.loads((COMPONENT_DIR / "manifest.json").read_text(encoding="utf-8"))
        setup_source = (COMPONENT_DIR / "__init__.py").read_text(encoding="utf-8")
        card_source = CARD_JS.read_text(encoding="utf-8")
        self.assertEqual(manifest["domain"], "roidmi_cordless_vacuum")
        self.assertIn("frontend", manifest["dependencies"])
        self.assertIn("add_extra_js_url", setup_source)
        self.assertIn("async_register_static_paths", setup_source)
        self.assertIn(
            'CARD_FILENAME = "ha-roidmi-cordless-vacuum-card.js"',
            setup_source,
        )
        self.assertIn("customElements.define(CARD_TYPE", card_source)
        self.assertIn("custom:${CARD_TYPE}", card_source)
        self.assertIn('CARD_TYPE = "ha-roidmi-cordless-vacuum-card"', card_source)
        self.assertIn('name: "Roidmi Vacuum"', card_source)
        self.assertIn("preview: true", card_source)
        self.assertIn("editor_image_label", card_source)
        self.assertIn("config.image", card_source)
        self.assertIn('"hass-more-info"', card_source)
        self.assertIn("_handleCardClick", card_source)


if __name__ == "__main__":
    unittest.main()
