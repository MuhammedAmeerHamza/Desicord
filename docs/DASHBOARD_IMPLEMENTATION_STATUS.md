# Dashboard implementation status

Last reviewed: 2026-12-09

## Implemented in main
- Discord OAuth login and manageable-server discovery.
- Per-guild overview endpoint with live cached member, role and text-channel counts.
- Fresh OAuth permission checks for guild overview, configuration and case-history endpoints.
- Persistent guild-isolated configuration in SQLite.
- Dashboard Working Controls page for welcome/goodbye messages, join auto-role, AutoMod, event logs and level-up announcement destination/template.
- Bot handlers for join/leave, auto-role, invite filtering, blocked phrases, repeated-message burst detection, and optional metadata-only message edit/delete logs.
- Slash moderation commands: /warn, /timeout, /kick, /ban and /purge.
- Per-guild moderation case history API.
- Existing Meme Center and XP/rank/leaderboard commands retained.
- CI compiles Python modules and runs unit tests for guild settings/case isolation.

## Deployment prerequisites and not yet verified live
- Enable Server Members Intent and Message Content Intent in the Discord Developer Portal.
- Ensure Desicord has the Discord permissions listed in README and a suitable role hierarchy.
- Redeploy the merged main branch on FadeHost and test in a real Discord test server.
- CI passing does not replace live Discord end-to-end tests.

## Not implemented yet
- YouTube/Twitch notifications and supported official integrations for other social platforms.
- Scheduled messages.
- Reaction/button/dropdown role panels.
- Full advanced moderation case-management UI, unban flow, warning escalation and configurable AutoMod actions/exemptions.
- Full leveling reward role editor and per-guild XP controls beyond existing command/settings.
- Configuration export/import, richer audit logs and automated retention/deletion controls.

## Completion rule
A module is complete only after its UI loads saved values, the API authorizes the exact guild, data persists across restart, bot handlers use the settings, and automated plus live tests pass. Never label a placeholder as active.
