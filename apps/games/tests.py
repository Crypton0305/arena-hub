from django.test import Client, TestCase
from django.urls import reverse


class GameListTests(TestCase):
    """Supported games directory."""

    def setUp(self):
        self.client = Client()

    def test_games_list_renders_all_supported_games(self):
        response = self.client.get(reverse("games:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Supported Games")
        self.assertContains(response, "Valorant")
        self.assertContains(response, "Counter-Strike 2")
        self.assertContains(response, "Dota 2")
        self.assertContains(response, "League of Legends")
        self.assertContains(response, "EA Sports FC 25")
        self.assertContains(response, "Rocket League")


class GameDetailTests(TestCase):
    """Game details page with game-specific tournament listings."""

    def setUp(self):
        self.client = Client()

    def test_game_detail_renders(self):
        response = self.client.get(reverse("games:detail", kwargs={"slug": "valorant"}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Valorant")
        self.assertContains(response, "Riot Games")
        self.assertContains(response, "Game Information")
        self.assertContains(response, "Supported Formats")
        self.assertContains(response, "Valorant Champions Circuit")

    def test_game_detail_status_filter(self):
        response = self.client.get(
            reverse("games:detail", kwargs={"slug": "cs2"}), {"status": "completed"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "CS2 Tactical Masters Open")  # upcoming

    def test_game_detail_empty_status_shows_empty_state(self):
        response = self.client.get(
            reverse("games:detail", kwargs={"slug": "dota-2"}), {"status": "ongoing"}
        )
        self.assertContains(response, "No tournaments found")

    def test_game_detail_404_for_unknown_slug(self):
        response = self.client.get(reverse("games:detail", kwargs={"slug": "pac-man"}))
        self.assertEqual(response.status_code, 404)
