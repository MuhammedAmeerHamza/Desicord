# Desicord 🇵🇰

<div align="center">

  <h2>A little desi masti for your Discord server.</h2>
  <p>Pakistani jokes • Chai humour • Friendly roasts • Memes • Trivia • Member leveling</p>

</div>

---

## About

**Desicord** is a Pakistani-flavoured Discord entertainment bot built to bring desi humour and casual entertainment to your community. It includes Roman Urdu-style jokes, chai-themed replies, friendly roasts, a configurable meme feed, trivia, a number-guessing game and a lightweight server leveling system.

## Features

- **Desi fun:** Pakistani-style jokes, chai humour and friendly roasts.
- **Meme Center:** choose multiple meme categories, regions/cultures and preferred languages for each server.
- **Nostalgia & Archive:** includes classic internet meme communities and throwback formats.
- **Quick fun:** Pakistan/general-knowledge trivia and a number-guessing game.
- **Leveling:** members earn 15–25 XP from eligible messages, with a 60-second per-member cooldown, persistent per-server XP, level-up announcements and a top-10 leaderboard.
- **Top.gg voting rewards:** verified Top.gg v1 votes award 10 global points per vote credit, with duplicate-delivery protection, personal vote stats, a global voter leaderboard and optional per-server role rewards.
- **Server controls:** admins can enable or disable leveling with `/level-settings`.
- **Control Center:** `/desicord` opens an interactive server panel with community profiles, feature availability, settings, roadmap and release history.
- **Automatic Server Builder:** `/server-templates` (also available from the Control Center) offers 13 templates including Gaming, Education, Workplace, Anime, Creator, Music, Software & Development, Business, Social, Support, Events, Esports and Art. It previews and creates roles, categories, text/voice/announcement channels and permission overwrites. Owner/Administrator only; the bot must have Manage Roles and Manage Channels. Existing matching objects are skipped rather than duplicated.
- **Rules Builder:** dashboard users with Manage Server or Administrator can choose from three rules templates, edit the wording, preview the rules card, upload a custom banner or use Desicord's generated banner, then publish and pin one rules message. Replacing rules removes the previous Desicord rules post; removing the published post is also available.
- **Server-specific preferences:** Meme Center selections are saved separately for each Discord server using SQLite.
- **Slash commands:** commands are available through Discord's application-command interface.

## Commands

| Command | What it does | Who can use it |
| --- | --- | --- |
| `/desicord` | Opens the interactive Control Center and lets admins choose a community profile or open Server Templates. | Everyone; server owner/Administrator for template creation |\n| `/server-templates` | Opens the visual template builder; preview and create roles, categories, channels and permission layouts. | Server owner or Administrator only |
| `/roadmap` | Shows project milestone progress. | Everyone |
| `/changelog` | Shows published releases and unreleased work. | Everyone |
| `/about` | Shows current version and project information. | Everyone |
| `/help` | Shows Desicord's command guide. | Everyone |
| `/joke` | Sends a random Pakistani/desi joke. | Everyone |
| `/meme` | Fetches a non-NSFW image meme using the server's saved Meme Center preferences. Use it inside a server. | Everyone |
| `/meme-settings` | Opens the interactive Meme Center. Select multiple categories, regions/cultures and preferred languages, then save the choices for the server. | Members with **Manage Server** permission |
| `/chai` | Sends a random chai-themed Pakistani humour response. | Everyone |
| `/roast` | Sends a light-hearted roast. You can choose a server member; if you leave the member option blank, it roasts you. | Everyone |
| `/trivia` | Starts a random Pakistan/general-knowledge question for you in the server. | Everyone |
| `/answer` | Submits your answer to your active trivia question. An incorrect answer lets you try again. | Everyone |
| `/guess_start` | Starts your own number-guessing game with a hidden number from 1 to 10. | Everyone |
| `/guess` | Makes a guess in your active number game. Desicord tells you whether to guess higher or lower. | Everyone |
| `/rank` | Shows your level, total XP and progress to the next level. An optional member can be selected. | Everyone |
| `/leaderboard` | Shows the server's top 10 members by XP. | Everyone |
| `/level-settings` | Enables or disables leveling for the server. | Members with **Manage Server** permission |
| `/vote` | Opens Desicord's Top.gg voting page. | Everyone |
| `/votes` | Shows your verified vote events, vote credits and points. | Everyone |
| `/vote-rewards` | Explains the voting reward system. | Everyone |
| `/vote-leaderboard` | Shows the global Top.gg voter leaderboard. | Everyone |
| `/vote-role` | Configures an automatic voter role after a chosen number of vote credits. | Members with **Manage Server** permission |
| `/vote-role-clear` | Removes this server's automatic voter role reward. | Members with **Manage Server** permission |

### Using Meme Center

1. A server member with **Manage Server** permission runs `/meme-settings`.
2. Choose one or more meme categories, regions/cultures and preferred languages from the menus.
3. Press **Save preferences**.
4. Anyone in the server can use `/meme` to request a meme from the selected source communities.

The default preferences focus on Pakistani content, with English, Urdu and Roman Urdu selected. Available categories include Gaming, Programming, Anime, School & study, Sports, Dark humour, Wholesome, **Nostalgia & Archive**, Pakistani, Indian, Bangladeshi, Filipino, Western, Russian and Global.

**Meme source note:** the current Meme Center fetches public posts through the free Meme API from selected Reddit communities. Source communities can be unavailable or return no suitable image, so a request may occasionally return no meme. NSFW and spoiler posts are skipped. Language preferences are saved and shown, but the current source-selection system does not verify the actual language of each post; a selected language is therefore a preference, not a guaranteed language filter.

## Setup

### Requirements

- Python 3.10 or newer
- A Discord application and bot token
- Git (optional, for cloning the repository)

### 1. Create your Discord bot

1. Open the [Discord Developer Portal](https://discord.com/developers/applications).
2. Create an application and add a bot user.
3. Copy the bot token and keep it private.
4. Under **OAuth2 → URL Generator**, select `bot` and `applications.commands`.
5. Grant the permissions the bot needs to send messages and use application commands, then use the generated invite URL.

### 2. Download the project

```bash
git clone https://github.com/MuhammedAmeerHamza/Desicord.git
cd Desicord
```

### 3. Install dependencies

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\\Scripts\\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Then install the packages:

```bash
pip install -r requirements.txt
```

### 4. Configure the bot token

Copy `.env.example` to `.env` and set your token:

```env
DISCORD_TOKEN=your_bot_token_here
```

Never commit your real `.env` file or share your token.

### 5. Run Desicord

```bash
python bot.py
```

## In-Discord Control Center

Run `/desicord` in a server to open the interactive Control Center. Server managers can select a community profile: Gaming, Education and Study, Workplace and Team, General Community, or Creator and Fan Community. The panel provides Overview, Features, Roadmap, Changelog and Settings sections. The selected profile is stored per server in SQLite. The current panel can toggle member leveling; Meme Center preferences remain available through `/meme-settings`. Features marked Planned are ideas for future releases and are not active functionality.

The roadmap percentage is calculated from the eight milestones listed in `control_center.py`; it is a project milestone measure, not Top.gg vote growth, bot uptime or server membership growth. The published version comes from the GitHub release tag and is not incremented for untagged commits.

## Automatic Server Builder\n\nChoose from 13 starting layouts: Gaming, Education & Study, Workplace & Team, Anime & Manga, Creator & Streamer, Music, Software & Development, Business & Startup, Social & Friendship, Support & Helpdesk, Events & Clubs, Esports & Tournaments, and Art & Design. The Software & Development layout includes dedicated discussion areas for software, bot, API and game development, releases, roadmaps, bug reports, feature requests, testing and maintainer coordination.\n\nThe builder lets an authorised server owner or Administrator choose public, private or invite-only access and clean, emoji/separator or Unicode-styled naming. It previews the plan before creation. The build engine creates template roles, categories, text channels, voice channels, announcement channels where available, and channel permission overwrites. It never grants the Discord Administrator permission to a generated role. Existing matching roles/channels are skipped to reduce duplicates. The original command channel is preserved by default; deleting it is an explicit optional action. Discord permissions and role hierarchy still apply, and partial API failures are reported rather than hidden.\n\n**Command note:** Discord does not allow a top-level slash command to be both a directly runnable `/desicord` command and a parent command with nested subcommands. To preserve the existing `/desicord` Control Center, the builder is exposed as `/server-templates` and as a button inside `/desicord`.\n\n## Dashboard and server management

The dashboard backend runs in the same `aiohttp` event loop as the Discord bot and is served at `/dashboard`. It uses Discord OAuth2 scopes `identify` and `guilds`; each guild-specific API request re-checks the signed-in user's Administrator or Manage Server permission and verifies that Desicord is present in that guild.

FadeHost environment variables (never commit their values):
- `TOPGG_WEBHOOK_SECRET`: the v1 webhook secret generated by Top.gg after the webhook URL is saved. Keep this private.
- `TOPGG_BOT_ID`: optional; defaults to Desicord's Discord application ID, `1492496068766732431`.

- `DISCORD_CLIENT_ID`: Desicord Application ID.
- `DISCORD_CLIENT_SECRET`: OAuth2 client secret for the same application (never use the bot token).
- `DASHBOARD_REDIRECT_URI`: exact HTTPS callback, e.g. `https://desicord.fadehost.app/auth/callback`.
- `PORT`: normally supplied by FadeHost; defaults to `8080`.

In Discord Developer Portal → OAuth2, add the exact callback URL under **Redirects**. The dashboard lists only servers where the signed-in user can manage the server and the bot is installed. Guild settings and moderation cases are stored separately by guild ID.

### Dashboard-connected modules in this build

- Welcome and goodbye messages with configurable channels and templates.
- Join auto-role with role-hierarchy checks.
- AutoMod for invite links, configured blocked phrases and repeated-message bursts.
- Event logging for member joins/leaves and optional message edit/delete metadata (message contents are not retained).
- Moderation slash commands: `/warn`, `/timeout`, `/kick`, `/ban` and `/purge`.
- Per-guild dashboard configuration and moderation-case APIs.
- Existing XP/rank/leaderboard system preserved, with configurable level-up announcement channel and text.
- Rules Builder with three editable presets, a live preview, optional custom PNG/JPG/WEBP banner upload (up to 4 MB), a generated Desicord banner, per-guild draft storage, send-and-pin, replace-old-message and remove-message actions. The bot needs View Channel, Send Messages, Embed Links, Attach Files and Manage Messages in the selected rules channel.

**Required Discord setup:** in Developer Portal → Bot → Privileged Gateway Intents, enable **Server Members Intent** and **Message Content Intent**. These are required for member join/leave events and message-based AutoMod. The bot also needs the appropriate channel permissions and, depending on enabled modules, Manage Roles, Manage Messages, Moderate Members, Kick Members and Ban Members. Its highest role must be above any role it assigns.

The dashboard includes a **Working Controls** page for the modules listed above. The older concept pages are not proof of functionality; do not enable a feature unless its backend and bot permissions are available.

YouTube/Twitch notifications, arbitrary Instagram/TikTok monitoring, scheduled messages, reaction-role panels and advanced moderation workflows are not included in this functional tranche. Instagram and TikTok support depends on permitted official API access; Desicord will not scrape accounts or ask users for social passwords.

GitHub Pages is only the static project/policy site. The live OAuth dashboard must run on the FadeHost backend origin at `https://desicord.fadehost.app/dashboard`.

Desicord syncs global slash commands on startup. Discord can take a little while to display newly synced global commands.

## Project structure

```text
Desicord/
├── bot.py
├── control_center.py
├── meme_center.py
├── leveling.py
├── requirements.txt
├── .env.example
└── README.md
```

## Privacy and safety

- Keep your Discord bot token private. If it is exposed, reset it in the Developer Portal immediately.
- Do not commit `.env` or other secret files.
- Meme Center preferences and leveling XP/settings are stored locally in the same SQLite database.
- Leveling does not read or store message contents. XP cooldowns are held in memory and reset when the bot restarts.
- Meme Center skips posts marked NSFW or spoiler by the source API, but external content and source availability can change.
- Roasts are intended to stay light-hearted and should not be used to harass members.

## Project status

Desicord is under active development. Commands and features may change as the project grows. The bot's Top.gg review/listing status is separate from this repository and should not be assumed from the presence of this README.

## Changelog

### Top.gg voting rewards

- Added the signed Top.gg v1 webhook at `/api/topgg/webhook`.
- Added replay-window and HMAC-SHA256 signature verification plus unique vote-ID deduplication.
- Added 10 global points per vote credit, personal vote stats, a global voter leaderboard and optional per-server voter roles.
- Added `/vote`, `/votes`, `/vote-rewards`, `/vote-leaderboard`, `/vote-role` and `/vote-role-clear`.

### Leveling update

- Added persistent per-server XP and member levels.
- Added `/rank`, `/leaderboard` and admin-only `/level-settings` commands.
- Added a 60-second XP cooldown and level-up announcements.

### Meme Center update

- Added the `/meme-settings` interactive settings command.
- Added per-server category, region/culture and language preferences stored in SQLite.
- Added the **Nostalgia & Archive** category.
- Connected `/meme` to each server's saved preferences.
- Expanded the `/help` command to include the Meme Center.

### Core bot

- Added Pakistani/desi jokes and chai-themed responses.
- Added friendly roasts.
- Added Pakistan/general-knowledge trivia with `/answer`.
- Added a per-user number-guessing game with `/guess_start` and `/guess`.


## Legal

- [Terms of Service](https://muhammedameerhamza.github.io/Desicord/terms.html)
- [Privacy Policy](https://muhammedameerhamza.github.io/Desicord/privacy.html)
- [Desicord policy home](https://muhammedameerhamza.github.io/Desicord/)

## Contributing

Suggestions, bug reports and feature ideas are welcome. Please open an issue with clear steps to reproduce a bug or a description of the improvement.

## License

MIT — see [LICENSE](LICENSE).
