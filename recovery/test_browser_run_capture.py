import unittest

from browser_run_capture import verify_browser_run_response
from raw_byte_recovery import pages_hash, verification_hash


HOST = "aa5ab3e6.theprobablyproject.pages.dev"


class BrowserRunCaptureTests(unittest.TestCase):
    def setUp(self):
        self.html = "<!doctype html><html><body>Omega fixture</body></html>"
        self.data = self.html.encode("utf-8")
        self.expected = pages_hash(self.data, "about.html")
        self.requested = f"https://{HOST}/about.html"

    def response(self, **overrides):
        value = {
            "success": True,
            "result": self.html,
            "meta": {
                "status": 200,
                "finalUrl": f"https://{HOST}/about",
                "contentType": "text/html",
            },
        }
        value.update(overrides)
        return value

    def test_exact_html_result_is_accepted_after_clean_url_redirect(self):
        data, receipt = verify_browser_run_response(
            self.response(), "/about.html", self.expected, self.requested, HOST
        )
        self.assertEqual(data, self.data)
        self.assertTrue(receipt["verified"])
        self.assertEqual(receipt["observed_pages_blake3"], self.expected)

    def test_css_result_is_accepted_only_as_exact_raw_text(self):
        css = "body{color:#222}\n"
        expected = pages_hash(css.encode("utf-8"), "site.css")
        response = {
            "success": True,
            "result": css,
            "meta": {
                "status": 200,
                "finalUrl": f"https://{HOST}/assets/site.css",
                "contentType": "text/css",
            },
        }
        data, receipt = verify_browser_run_response(
            response, "/assets/site.css", expected,
            f"https://{HOST}/assets/site.css", HOST
        )
        self.assertEqual(data, css.encode("utf-8"))
        self.assertTrue(receipt["verified"])

    def test_legacy_raw_byte_mode_is_verified_from_exact_browser_result(self):
        css = "body{color:#123}\n"
        data = css.encode("utf-8")
        expected = verification_hash(data, "site.css", "blake3_raw_bytes_legacy")
        response = {
            "success": True,
            "result": css,
            "meta": {
                "status": 200,
                "finalUrl": f"https://{HOST}/assets/site.css",
                "contentType": "text/css",
            },
        }
        recovered, receipt = verify_browser_run_response(
            response, "/assets/site.css", expected,
            f"https://{HOST}/assets/site.css", HOST, "blake3_raw_bytes_legacy"
        )
        self.assertEqual(recovered, data)
        self.assertTrue(receipt["verified"])
        self.assertEqual(receipt["hash_mode"], "blake3_raw_bytes_legacy")

    def test_css_from_browser_plain_text_viewer_is_extracted_exactly(self):
        css = 'body{content:"A&B";}\n'
        expected = pages_hash(css.encode("utf-8"), "site.css")
        response = {
            "success": True,
            "result": '<html><body><pre>body{content:&quot;A&amp;B&quot;;}\n</pre></body></html>',
            "meta": {
                "status": 200,
                "finalUrl": f"https://{HOST}/assets/site.css",
                "contentType": "text/html",
            },
        }
        data, receipt = verify_browser_run_response(
            response, "/assets/site.css", expected,
            f"https://{HOST}/assets/site.css", HOST
        )
        self.assertEqual(data, css.encode("utf-8"))
        self.assertEqual(receipt["result_representation"], "preformatted-resource-text")

    def test_mismatched_rendered_result_is_rejected(self):
        response = self.response(result=self.html + "<!-- wrapped -->")
        with self.assertRaisesRegex(ValueError, "not byte-identical"):
            verify_browser_run_response(
                response, "/about.html", self.expected, self.requested, HOST
            )

    def test_failed_api_response_is_rejected(self):
        response = self.response(success=False)
        with self.assertRaisesRegex(ValueError, "success is not true"):
            verify_browser_run_response(
                response, "/about.html", self.expected, self.requested, HOST
            )

    def test_non_200_status_is_rejected(self):
        response = self.response(meta={"status": 429, "finalUrl": self.requested})
        with self.assertRaisesRegex(ValueError, "status is not 200"):
            verify_browser_run_response(
                response, "/about.html", self.expected, self.requested, HOST
            )

    def test_request_or_final_host_change_is_rejected(self):
        response = self.response(meta={"status": 200, "finalUrl": "https://theprobablyproject.pages.dev/about"})
        with self.assertRaisesRegex(ValueError, "Final URL left"):
            verify_browser_run_response(
                response, "/about.html", self.expected, self.requested, HOST
            )

    def test_unexpected_final_path_is_rejected(self):
        response = self.response(meta={"status": 200, "finalUrl": f"https://{HOST}/different-page"})
        with self.assertRaisesRegex(ValueError, "clean-URL equivalent"):
            verify_browser_run_response(
                response, "/about.html", self.expected, self.requested, HOST
            )


if __name__ == "__main__":
    unittest.main()
