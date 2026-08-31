import sys
import subprocess
import unittest
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR))

import publish


def valid_payload():
    return {
        "articles": [
            {
                "title": "一篇合格的标题",
                "author": "作者",
                "digest": "一段合格摘要",
                "content": "<section>正文</section>",
                "content_source_url": "",
                "thumb_media_id": "media-id",
                "show_cover_pic": 1,
            }
        ]
    }


class PublishValidationTests(unittest.TestCase):
    def test_valid_draft_passes_local_validation(self):
        publish.validate_draft_payload(valid_payload())

    def test_empty_digest_is_allowed(self):
        payload = valid_payload()
        payload["articles"][0]["digest"] = ""

        publish.validate_draft_payload(payload)

    def test_missing_digest_is_allowed(self):
        payload = valid_payload()
        del payload["articles"][0]["digest"]

        publish.validate_draft_payload(payload)

    def test_missing_cover_media_id_fails_before_network(self):
        payload = valid_payload()
        payload["articles"][0]["thumb_media_id"] = ""

        with self.assertRaisesRegex(ValueError, "thumb_media_id"):
            publish.validate_draft_payload(payload)

    def test_title_and_digest_limits_are_checked(self):
        payload = valid_payload()
        payload["articles"][0]["title"] = "题" * 33

        with self.assertRaisesRegex(ValueError, "title"):
            publish.validate_draft_payload(payload)

        payload = valid_payload()
        payload["articles"][0]["digest"] = "摘" * 129
        with self.assertRaisesRegex(ValueError, "digest"):
            publish.validate_draft_payload(payload)

    def test_validate_draft_cli_never_requests_a_token(self):
        fixture = SKILL_DIR / "tests" / "fixtures" / "valid-draft.json"
        result = subprocess.run(
            [sys.executable, str(SKILL_DIR / "publish.py"), "validate_draft", str(fixture)],
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("草稿校验通过：1 篇文章", result.stdout)


if __name__ == "__main__":
    unittest.main()
