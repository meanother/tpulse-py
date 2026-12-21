"""Opt-in check against the public Pulse service. Run with pytest tests/live.py."""

from tpulse import TinkoffPulse


def test_live_profile_and_posts():
    with TinkoffPulse(timeout=10) as client:
        page = client.get_posts_by_ticker("SBER", limit=2)
        assert page and page["items"] and page["hasNext"]
        following = client.get_posts_by_ticker("SBER", cursor=page["nextCursor"], limit=2)
        assert following and following["items"]
        assert following["items"][0]["id"] != page["items"][0]["id"]

        post = page["items"][0]
        author = client.get_user_info(post["nickname"])
        assert author and author["id"] == post["profileId"]
        posts = client.get_posts_by_user_id(author["id"], limit=2)
        assert posts and posts["items"]
        assert all(item["profileId"] == author["id"] for item in posts["items"])
