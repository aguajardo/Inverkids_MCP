import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("BACKEND_BASE_URL", "https://example.invalid")
os.environ.setdefault("INVERKIDS_AUTH_TOKEN", "test-only")

from src.infrastructure.auth.credentials import Credential, current_credential
from src.mcp.tools import reports

SCHOOL_ID = "00000000-0000-4000-8000-000000000001"
REPORT_ID = "00000000-0000-4000-8000-000000000002"
TEMPLATE_ID = "00000000-0000-4000-8000-000000000003"


class ReportToolsTests(unittest.TestCase):
    def test_no_fallback_to_shared_admin(self):
        for credential in (None, Credential(kind="service_key", backend_token=None)):
            token = current_credential.set(credential)
            try:
                with self.assertRaises(PermissionError):
                    reports.get_school_reports(SCHOOL_ID)
                with self.assertRaises(PermissionError):
                    reports.get_report_templates()
            finally:
                current_credential.reset(token)

    def test_forwards_all_four_calls_with_scoped_credentials(self):
        client = Mock()
        token = current_credential.set(Credential(kind="oauth", backend_token="ikj_caller"))
        try:
            with patch.object(reports, "get_backend_client", return_value=client):
                reports.get_school_reports(SCHOOL_ID, "draft", "reporte_personalizado", 3, 2)
                client.get.assert_called_with("/api/mcp/get_school_reports", params={
                    "school_id": SCHOOL_ID, "status": "draft", "template_key": "reporte_personalizado",
                    "limit": 3, "offset": 2,
                })
                reports.get_school_report_detail(REPORT_ID, True)
                client.get.assert_called_with("/api/mcp/get_school_report_detail", params={
                    "report_id": REPORT_ID, "include_snapshot": True,
                })
                reports.get_report_templates(4, 1)
                client.get.assert_called_with("/api/mcp/get_report_templates", params={"limit": 4, "offset": 1})
                reports.get_report_template_detail(TEMPLATE_ID)
                client.get.assert_called_with("/api/mcp/get_report_template_detail", params={"template_id": TEMPLATE_ID})
        finally:
            current_credential.reset(token)

    def test_snapshot_is_opt_in(self):
        token = current_credential.set(Credential(kind="job_token", backend_token="ikj_caller"))
        try:
            with patch.object(reports, "get_backend_client") as factory:
                reports.get_school_report_detail(REPORT_ID)
                self.assertFalse(factory.return_value.get.call_args.kwargs["params"]["include_snapshot"])
        finally:
            current_credential.reset(token)

    def test_rejects_invalid_input(self):
        for call in (
            lambda: reports.get_school_reports("not-a-uuid"),
            lambda: reports.get_school_reports(SCHOOL_ID, status="secret"),
            lambda: reports.get_school_reports(SCHOOL_ID, limit=101),
            lambda: reports.get_report_templates(offset=-1),
            lambda: reports.get_school_report_detail(REPORT_ID, "yes"),
            lambda: reports.get_report_template_detail("bad-id"),
        ):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
