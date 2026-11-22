import unittest
from unittest.mock import Mock
from src.tiktok_oauth import TikTokAuthError, refresh_tiktok_access


class TokenRotationTests(unittest.TestCase):
    def env(self):
        return {
            "TIKTOK_CLIENT_KEY": "client-key",
            "TIKTOK_CLIENT_SECRET": "client-secret",
            "TIKTOK_REFRESH_TOKEN": "old-refresh",
            "TIKTOK_SECRET_ROTATOR_PAT": "secret-write-permission",
            "GITHUB_REPOSITORY": "mukudahal/MANTRAS-TIKTOK",
        }

    def test_refresh_must_persist_rotated_secret(self):
        reply = Mock()
        reply.json.return_value = {
            "access_token": "new-access", "refresh_token": "new-refresh",
            "expires_in": 7200
        }
        session = Mock()
        session.post.return_value = reply
        writes = []
        def writer(token, pat, session):
            writes.append(token)
        result = refresh_tiktok_access(self.env(), session, writer)
        self.assertEqual(result, "new-access")
        self.assertEqual(writes, ["new-refresh"])
        self.assertEqual(session.post.call_args.kwargs["data"]["grant_type"], "refresh_token")

    def test_refuses_unpersistable_rotation(self):
        session = Mock()
        reply = Mock()
        reply.json.return_value = {"access_token": "a", "refresh_token": "b"}
        session.post.return_value = reply
        def blocked(*args, **kwargs):
            raise TikTokAuthError("No secure credential storage")
        with self.assertRaises(TikTokAuthError):
            refresh_tiktok_access(self.env(), session, blocked)

    def test_repo_scope_must_match(self):
        e = self.env()
        e["GITHUB_REPOSITORY"] = "someone-else/other-repo"
        with self.assertRaises(TikTokAuthError):
            refresh_tiktok_access(e, Mock(), writer=lambda *args, **kwargs: None)


if __name__ == "__main__":
    unittest.main()
