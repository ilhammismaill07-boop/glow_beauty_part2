"""Retrieves Reddit posts for the Glow Beauty website."""

import logging

import requests

logger = logging.getLogger(__name__)


def get_reddit_posts(subreddit="BeautyRecommendation"):
    """Fetch posts from a subreddit and return a list of posts."""

    url = f"https://www.reddit.com/r/{subreddit}/.json"
    headers = {"User-Agent": "DjangoEcommerceApp/1.0"}

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=10,
        )
        response.raise_for_status()

        data = response.json()
        posts = []

        # Extract the required information from each post.
        for item in data["data"]["children"]:
            post = item["data"]

            posts.append(
                {
                    "title": post["title"],
                    "author": post["author"],
                    "url": "https://www.reddit.com" + post["permalink"],
                }
            )

        return posts

    except (requests.RequestException, ValueError, KeyError) as error:
        logger.warning("Failed to retrieve Reddit posts: %s", error)
        return None
