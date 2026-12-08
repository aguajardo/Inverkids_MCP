import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("BACKEND_BASE_URL", "https://example.invalid")
os.environ.setdefault("INVERKIDS_AUTH_TOKEN", "test-only")

from src.infrastructure.auth.credentials import Credential, current_credential
from src.mcp.tools import learning_content


class LearningContentTests(unittest.TestCase):
    def test_requires_user_scoped_credential(self):
        token = current_credential.set(None)
        try:
            with self.assertRaises(PermissionError):
                learning_content.search_learning_content(["ahorro"])
        finally:
            current_credential.reset(token)

    def test_forwards_keywords_and_user_context(self):
        client = Mock()
        client.get.return_value = {"results": []}
        token = current_credential.set(Credential(kind="job_token", backend_token="ikj_test"))
        try:
            with patch.object(learning_content, "get_backend_client", return_value=client):
                learning_content.search_learning_content(["ahorro", "dinero"], "es", 3)
            client.get.assert_called_once_with(
                "/api/mcp/search_learning_content",
                params={"keywords[]": ["ahorro", "dinero"], "language": "es", "limit": 3},
            )
        finally:
            current_credential.reset(token)

    def test_rejects_invalid_arguments(self):
        with self.assertRaises(ValueError):
            learning_content.search_learning_content([])
        with self.assertRaises(ValueError):
            learning_content.get_learning_content("id", "fr")

    def test_rejects_shared_service_credential(self):
        token = current_credential.set(Credential(kind="service_key", backend_token=None))
        try:
            with self.assertRaises(PermissionError):
                learning_content.get_learning_content("source-id")
        finally:
            current_credential.reset(token)

    def test_retrieval_forwards_id_without_using_admin_credentials(self):
        client = Mock()
        token = current_credential.set(Credential(kind="job_token", backend_token="ikj_test"))
        try:
            with patch.object(learning_content, "get_backend_client", return_value=client):
                learning_content.get_learning_content("source-id", "en")
            client.get.assert_called_once_with(
                "/api/mcp/get_learning_content", params={"content_id": "source-id", "language": "en"}
            )
        finally:
            current_credential.reset(token)


if __name__ == "__main__":
    unittest.main()
