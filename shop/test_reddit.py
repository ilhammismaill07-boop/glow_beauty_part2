"""Tests for the Reddit integration and Glam Corner page."""

from unittest.mock import Mock, patch

import requests
from django.test import TestCase
from django.urls import reverse

from .functions.reddit import get_reddit_posts


class RedditTests(TestCase):
    """Tests the retrieval and display of Reddit posts."""

    @patch("shop.functions.reddit.requests.get")
    def test_get_reddit_posts(self, mock_get):
        """Check that Reddit post information is extracted correctly."""

        response = Mock()
        response.json.return_value = {
            "data": {
                "children": [
                    {
                        "data": {
                            "title": "Favourite beauty products",
                            "author": "testuser",
                            "permalink": (
                                "/r/BeautyRecommendation/comments/"
                                "123/beauty_products/"
                            ),
                        }
                    }
                ]
            }
        }

        mock_get.return_value = response

        posts = get_reddit_posts()

        self.assertEqual(len(posts), 1)
        self.assertEqual(
            posts[0]["title"],
            "Favourite beauty products",
        )
        self.assertEqual(posts[0]["author"], "testuser")
        self.assertTrue(posts[0]["url"].startswith("https://www.reddit.com/"))

        mock_get.assert_called_once_with(
            "https://www.reddit.com/r/BeautyRecommendation/.json",
            headers={"User-Agent": "DjangoEcommerceApp/1.0"},
            timeout=10,
        )

    @patch("shop.functions.reddit.requests.get")
    def test_reddit_request_failure(self, mock_get):
        """Check that a failed Reddit request is handled correctly."""

        mock_get.side_effect = requests.RequestException("Request failed")

        with self.assertLogs(
            "shop.functions.reddit",
            level="WARNING",
        ):
            posts = get_reddit_posts()

        self.assertIsNone(posts)

    @patch("shop.functions.reddit.requests.get")
    def test_empty_reddit_response(self, mock_get):
        """Check that an empty list of posts is handled correctly."""

        response = Mock()
        response.json.return_value = {"data": {"children": []}}

        mock_get.return_value = response

        posts = get_reddit_posts()

        self.assertEqual(posts, [])

    @patch("shop.views.get_reddit_posts")
    def test_reddit_feed_page(self, mock_posts):
        """Check that posts are displayed on the Glam Corner page."""

        mock_posts.return_value = [
            {
                "title": "Favourite beauty products",
                "author": "testuser",
                "url": "https://www.reddit.com/r/BeautyRecommendation/",
            }
        ]

        response = self.client.get(reverse("reddit_feed"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Glam Corner")
        self.assertContains(response, "Favourite beauty products")
        self.assertContains(response, "testuser")
        self.assertContains(response, "View original post")

    @patch("shop.views.get_reddit_posts")
    def test_reddit_feed_error(self, mock_posts):
        """Check that an error message appears if Reddit is unavailable."""

        mock_posts.return_value = None

        response = self.client.get(reverse("reddit_feed"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Reddit posts are currently unavailable.",
        )

    @patch("shop.views.get_reddit_posts")
    def test_reddit_feed_empty(self, mock_posts):
        """Check that a message appears when there are no posts."""

        mock_posts.return_value = []

        response = self.client.get(reverse("reddit_feed"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "No posts are currently available.",
        )
