# SPORTY WHALE Telegram Bot

Telegram bot: `@SportyWhaleIntelBot`  
Channel: `@sportywhale`  
Hosting: Render Background Worker (long polling)

## Included
- `/start`, `/help`, `/id`, `/tips`, `/status`
- Admin-only `/addtip` and `/settle`
- Admin-only `/testpost` to verify channel posting
- Maximum five manually entered selections per UTC day
- SQLite record of selections and WIN/LOSS/VOID/PENDING outcomes
- 30-day paper-testing summary

**Important:** This package does not contain a live prediction engine or independently verified tipster feed. An admin enters selections manually. It tracks outcomes; it does not guarantee results or place bets.

## Deploy on Render
1. Extract this ZIP.
2. Upload the files to a new GitHub repository.
3. In Render, choose **New + → Background Worker** and connect the repository.
4. Build command: `pip install -r requirements.txt`
5. Start command: `python bot.py`
6. Add environment variables:
   - `TELEGRAM_BOT_TOKEN` = token from BotFather (keep private)
   - `TELEGRAM_ADMIN_ID` = your numeric Telegram user ID (get it by messaging the bot `/id`)
   - `TELEGRAM_CHANNEL_ID` = `@sportywhale` (or the channel's numeric ID)
7. Ensure the bot is an administrator in `@sportywhale` with permission to post messages.
8. Deploy. Check Render logs for “SPORTY WHALE bot starting”.

## First test
1. Open Telegram and message `@SportyWhaleIntelBot` with `/start`.
2. Send `/id`; copy the numeric ID into Render as `TELEGRAM_ADMIN_ID`, then redeploy.
3. Send `/testpost` and confirm the test message appears in `@sportywhale`.
4. Add a test selection:
   `/addtip Team A vs Team B|Under 3.5|Under 3.5 goals|1.45`
5. Check `/tips`, then record a result with `/settle 1 WIN` (replace 1 with the actual ID).
6. Check `/status`.

## Security and persistence
Never paste your bot token into public GitHub files or chat. Store it only as a private Render environment variable. SQLite is suitable for a simple test deployment; for durable production records, attach persistent storage or use a managed database. Render worker restarts may otherwise lose local database files.

## Notes
- Daily cap uses UTC calendar days.
- The 30-day summary is a paper-tracking statistic, not a promise of future accuracy.
