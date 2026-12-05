# Desicord 🇵🇰

<div align="center">

  <h2>A little desi masti for your Discord server.</h2>
  <p>Pakistani jokes • Chai humour • Friendly roasts • Memes • Trivia</p>

</div>

---

## About

**Desicord** is a Pakistani-flavoured Discord entertainment bot built to bring desi humour and casual entertainment to your community. It includes Roman Urdu-style jokes, chai-themed replies, friendly roasts, a configurable meme feed, trivia and a number-guessing game.

## Features

- **Desi fun:** Pakistani-style jokes, chai humour and friendly roasts.
- **Meme Center:** choose multiple meme categories, regions/cultures and preferred languages for each server.
- **Nostalgia & Archive:** includes classic internet meme communities and throwback formats.
- **Quick fun:** Pakistan/general-knowledge trivia and a number-guessing game.
- **Server-specific preferences:** Meme Center selections are saved separately for each Discord server using SQLite.
- **Slash commands:** commands are available through Discord's application-command interface.

## Commands

| Command | What it does | Who can use it |
| --- | --- | --- |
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

Desicord syncs global slash commands on startup. Discord can take a little while to display newly synced global commands.

## Project structure

```text
Desicord/
├── bot.py
├── meme_center.py
├── requirements.txt
├── .env.example
└── README.md
```

## Privacy and safety

- Keep your Discord bot token private. If it is exposed, reset it in the Developer Portal immediately.
- Do not commit `.env` or other secret files.
- Meme Center stores server preferences locally in an SQLite database.
- Meme Center skips posts marked NSFW or spoiler by the source API, but external content and source availability can change.
- Roasts are intended to stay light-hearted and should not be used to harass members.

## Project status

Desicord is under active development. Commands and features may change as the project grows. The bot's Top.gg review/listing status is separate from this repository and should not be assumed from the presence of this README.

## Changelog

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

## Contributing

Suggestions, bug reports and feature ideas are welcome. Please open an issue with clear steps to reproduce a bug or a description of the improvement.

## License

MIT — see [LICENSE](LICENSE).


## AI Companion (new, opt-in)

Desicord includes an optional Pakistani-style AI Companion powered by the Google Gemini Developer API. It speaks mainly English with occasional natural Roman Urdu, can answer direct mentions/replies, may occasionally join an approved conversation, and can post community discussion questions.

### Companion commands

| Command | What it does | Who can use it |
| --- | --- | --- |
| /companion channel_add | Approves a text channel and posts an AI-processing notice. | Manage Server |
| /companion channel_remove | Removes a channel from the allowlist. | Manage Server |
| /companion channels | Lists approved channels. | Everyone |
| /companion enable | Enables the Companion in approved channels and posts a transparency notice. | Manage Server |
| /companion disable | Disables the Companion for this server. | Manage Server |
| /companion pause | Temporarily pauses replies and scheduled questions. | Manage Server |
| /companion resume | Resumes a paused Companion. | Manage Server |
| /companion interval | Sets the scheduled discussion-question interval (20–360 minutes). | Manage Server |
| /companion status | Shows the server's Companion settings and usage caps. | Everyone |
| /companion privacy | Explains what message context is sent to Gemini. | Everyone |
| /companion ask | Asks the Companion a question in an approved channel. | Everyone |

The Companion responds to a direct mention or a reply to one of its messages. It may also participate occasionally in approved-channel conversation. Ambient replies are intentionally rare and cooldown-limited.

### Enable the Companion

1. Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/).
2. Add the key privately in your hosting provider's environment variables as GEMINI_API_KEY. Never put a real key in GitHub, this repository, or a Discord message.
3. Optionally set GEMINI_MODEL. The default is gemini-3.5-flash-lite.
4. In the [Discord Developer Portal](https://discord.com/developers/applications), open your application, go to Bot, and enable the privileged **Message Content Intent**.
5. Restart the bot after the environment variable and intent changes.
6. In your server, an admin runs /companion channel_add and selects a text channel. The bot posts a notice explaining that short excerpts may be sent to Google's Gemini API.
7. An admin runs /companion enable.

The bot needs permission to view the approved channel, read message history, send messages, and use application commands. Do not approve private staff channels or channels where members share confidential information.

### Privacy, limits and fallback

- The Companion operates only in channels explicitly approved by a server admin. It does not process DMs or unapproved channels.
- For a reply, it sends up to 10 short recent messages as context. It does not intentionally store chat transcripts.
- Google states that Gemini API free-tier content may be used to improve Google's products. Do not enable this feature in confidential or sensitive channels. Members should be informed before it is enabled.
- Initial per-server limits: 10 direct AI replies/hour, 5 ambient AI replies/hour, and 3 scheduled questions/day. Ambient replies also have channel and server cooldowns.
- If the Gemini key is missing or the API is unavailable, direct replies and scheduled questions use simple built-in fallback content. Ambient participation is skipped when AI is unavailable.
- The Companion is transparent that it is an AI. It is instructed to avoid harassment, targeted bullying, and jokes about sensitive traits. Server admins can use /companion pause or /companion disable at any time.
- The free tier has changing quotas and availability; these limits are safeguards set by Desicord, not a promise of Google's quota.

