import unittest

import discord

import server_templates


class ServerTemplateTests(unittest.TestCase):
    def test_thirteen_templates_are_available(self):
        self.assertEqual(len(server_templates.TEMPLATES), 13)
        self.assertIn("development", server_templates.TEMPLATES)

    def test_development_template_has_software_bot_api_and_game_channels(self):
        names = [name.casefold() for _, channels in server_templates.TEMPLATES["development"]["groups"] for name, _, _ in channels]
        joined = " ".join(names)
        for topic in ("software", "bot-development", "api-development", "game-development", "bug-reports", "release-announcements"):
            self.assertIn(topic, joined)

    def test_unicode_style_changes_ascii_names(self):
        self.assertNotEqual(server_templates._styled("Gaming Community", "unicode"), "Gaming Community")
        self.assertEqual(server_templates._styled("Gaming Community", "clean"), "Gaming Community")

    def test_owner_or_admin_authorization(self):
        class FakeGuild:
            owner_id = 100
        class FakeUser:
            id = 100
            guild_permissions = discord.Permissions(administrator=False)
        self.assertTrue(server_templates._is_owner_or_admin(FakeGuild(), FakeUser()))
        FakeUser.id = 200
        self.assertFalse(server_templates._is_owner_or_admin(FakeGuild(), FakeUser()))
        FakeUser.guild_permissions = discord.Permissions(administrator=True)
        self.assertTrue(server_templates._is_owner_or_admin(FakeGuild(), FakeUser()))

    def test_template_has_expected_channel_types(self):
        kinds = {kind for _, channels in server_templates.TEMPLATES["gaming"]["groups"] for _, kind, _ in channels}
        self.assertTrue({"text", "voice", "announcement"}.issubset(kinds))


if __name__ == "__main__":
    unittest.main()
