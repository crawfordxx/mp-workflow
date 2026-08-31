import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR))

import render


def build(md, images=None):
    meta, body = render.parse_frontmatter(md)
    blocks = render.parse_blocks(body)
    return render.render_article(meta, blocks, images or {})


class RenderTests(unittest.TestCase):
    def test_title_two_tone_and_line_break(self):
        html, _, _ = build("# 不缺创意 // ==缺的是判断==\n\n正文。")

        self.assertIn("<br/>", html)
        self.assertIn(">缺的是判断</span>", html)
        self.assertNotIn("==", html)

    def test_h2_auto_numbering(self):
        html, _, _ = build("# 标题\n\n## 第一节\n\n## 第二节")

        self.assertIn(">01</span>", html)
        self.assertIn(">02</span>", html)

    def test_quote_and_redcard(self):
        html, _, _ = build("> 引用一句\n\n>> 金句大字\n>> 金句副句\n")

        self.assertIn("border-left:3px solid #D5001C", html)
        self.assertIn("background:#D5001C", html)
        self.assertIn("金句副句", html)

    def test_manifesto_red_is_plain(self):
        html, _, _ = build("!! 判断==好的 skill==标准\n")

        self.assertNotIn("#FBE9EA", html)
        self.assertIn("color:#D5001C;", html)

    def test_safe_clickable_links(self):
        html, _, _ = build(
            "[官方文档](https://example.com/a?b=1&c=2) [坏链接](javascript:alert(1))"
        )

        self.assertIn('href="https://example.com/a?b=1&amp;c=2"', html)
        self.assertNotIn("javascript:", html)
        self.assertIn("坏链接", html)

    def test_image_mapping_is_escaped(self):
        html, _, n_imgs = build(
            "# 标题\n\n![图注](img/01.png)",
            images={"img/01.png": "https://mmbiz.example/image?a=1&b=2"},
        )

        self.assertIn('src="https://mmbiz.example/image?a=1&amp;b=2"', html)
        self.assertIn("图注", html)
        self.assertEqual(n_imgs, 1)

    def test_duo_images_side_by_side(self):
        html, _, n_imgs = build("# 标题\n\n![一](img/a.png)\n![二](img/b.png)\n")

        self.assertEqual(n_imgs, 2)
        self.assertIn("width:50%", html)
        self.assertIn("图 1", html)
        self.assertIn("图 2", html)

    def test_frontmatter_metadata_renders(self):
        html, _, _ = build("---\nissue: NO. 07\ncolumn: DEMO / NOTE\n---\n\n# 标题\n")

        self.assertIn("NO. 07", html)
        self.assertIn("DEMO / NOTE", html)

    def test_cli_smoke(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            article = temp_path / "article.md"
            output = temp_path / "content.html"
            preview = temp_path / "preview.html"
            article.write_text("---\nissue: NO. 01\n---\n\n# 标题\n\n正文", encoding="utf-8")

            subprocess.run(
                [
                    sys.executable,
                    str(SKILL_DIR / "render.py"),
                    str(article),
                    "-o",
                    str(output),
                    "--preview",
                    str(preview),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            preview_html = preview.read_text(encoding="utf-8")
            self.assertIn("复制 HTML", preview_html)
            self.assertIn("navigator.clipboard", preview_html)


if __name__ == "__main__":
    unittest.main()
