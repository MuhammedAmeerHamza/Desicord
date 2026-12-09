# Dashboard implementation status

This file is the honest status ledger for the Desicord dashboard. Do not describe a module as complete merely because its page or switch is visible.

## Current baseline inspected
- Discord OAuth login and manageable-server discovery exist.
- Per-request guild authorization exists for the live overview endpoint.
- Live member/role/text-channel statistics endpoint and frontend binding were recently added; deployment and live-host verification are still required.
- Existing bot features include Meme Center and SQLite leveling commands.
- The dashboard currently contains visual-only pages for moderation, welcome, auto roles, notifications, schedules and role library. These are not complete integrations in the baseline.
- Existing bot uses discord.py default intents; member join/leave automation requires the appropriate Members intent enabled in code and Discord Developer Portal.
- Existing OAuth sessions store access and refresh tokens in SQLite. Production hardening should review encryption at rest, cleanup/expiry, CSRF protection for state-changing endpoints and session revocation.

## Acceptance rule
No Demo/Preview control may be represented as active. Mark a feature Available only after backend persistence, bot event/command integration, guild authorization, restart persistence and tests have all passed.

## Known provider constraints
YouTube RSS can support public upload notices without scraping. Twitch live alerts require application credentials. Instagram/TikTok arbitrary-handle monitoring is not universally available through public APIs; do not claim support without a permitted API/provider.
