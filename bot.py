import os, sqlite3, logging
from datetime import datetime, timezone
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_ID = os.getenv("TELEGRAM_ADMIN_ID", "").strip()
CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "").strip()
DB_PATH = os.getenv("DB_PATH", "sporty_whale.db")
DAILY_LIMIT = 5
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("sporty-whale")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS tips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL, match_name TEXT NOT NULL, market TEXT NOT NULL,
        selection TEXT NOT NULL, odds REAL, result TEXT NOT NULL DEFAULT 'PENDING'
    )""")
    conn.commit()
    return conn

def is_admin(update):
    return bool(ADMIN_ID) and str(update.effective_user.id) == ADMIN_ID

def today():
    return datetime.now(timezone.utc).date().isoformat()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🐋 Welcome to SPORTY WHALE INTEL!\n\n"
        "Use /tips to view today's selections.\n"
        "Use /status for the paper-testing summary.\n"
        "Use /help to see commands.\n\n"
        "Selections are research/paper-test information, not guaranteed results."
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        "🐋 SPORTY WHALE COMMANDS\n"
        "/start – Start the bot\n/help – Show commands\n"
        "/tips – Today's selections\n/status – Paper-test performance\n"
        "/id – Show your Telegram user ID\n"
        "Admin: /addtip Match|Market|Selection|Odds\n"
        "Admin: /settle ID WIN|LOSS|VOID\n"
        "Admin: /testpost – Test channel posting"
    )
    await update.message.reply_text(msg)

async def id_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Your Telegram ID: {update.effective_user.id}")

async def tips(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = db()
    rows = conn.execute("SELECT * FROM tips WHERE substr(created_at,1,10)=? ORDER BY id", (today(),)).fetchall()
    conn.close()
    if not rows:
        await update.message.reply_text("No selections have been published today yet. Check again later.")
        return
    lines = ["🐋 SPORTY WHALE — TODAY'S PAPER SELECTIONS"]
    for r in rows:
        odds = f" | Odds: {r['odds']:.2f}" if r["odds"] is not None else ""
        lines.append(f"\n#{r['id']} {r['match_name']}\n{r['market']}: {r['selection']}{odds}\nStatus: {r['result']}")
    await update.message.reply_text("\n".join(lines))

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = db()
    rows = conn.execute("SELECT result, COUNT(*) n FROM tips WHERE created_at >= datetime('now','-30 days') GROUP BY result").fetchall()
    conn.close()
    counts = {r["result"]: r["n"] for r in rows}
    wins, losses, voids, pending = (counts.get(k, 0) for k in ("WIN", "LOSS", "VOID", "PENDING"))
    decided = wins + losses
    rate = (wins / decided * 100) if decided else 0
    await update.message.reply_text(
        "📊 SPORTY WHALE — LAST 30 DAYS\n"
        f"Won: {wins}\nLost: {losses}\nVoid: {voids}\nPending: {pending}\n"
        f"Settled win rate (excluding void): {rate:.1f}%\n"
        "This is paper-tracking of entered selections, not independently verified betting performance."
    )

async def addtip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("Admin access required.")
        return
    raw = " ".join(context.args)
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) not in (3, 4) or not all(parts[:3]):
        await update.message.reply_text("Format: /addtip Match|Market|Selection|Odds\nExample: /addtip Team A vs Team B|Under 3.5|Under 3.5 goals|1.45")
        return
    conn = db()
    count = conn.execute("SELECT COUNT(*) FROM tips WHERE substr(created_at,1,10)=?", (today(),)).fetchone()[0]
    if count >= DAILY_LIMIT:
        conn.close()
        await update.message.reply_text("Daily limit reached: five selections have already been entered.")
        return
    odds = None
    if len(parts) == 4 and parts[3]:
        try:
            odds = float(parts[3])
            if odds <= 1:
                raise ValueError()
        except ValueError:
            conn.close()
            await update.message.reply_text("Odds must be a number greater than 1.0.")
            return
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cur = conn.execute("INSERT INTO tips(created_at,match_name,market,selection,odds) VALUES(?,?,?,?,?)",
                       (stamp, parts[0], parts[1], parts[2], odds))
    tip_id = cur.lastrowid
    conn.commit()
    conn.close()
    odds_text = f"\nOdds: {odds:.2f}" if odds else ""
    post = f"🐋 SPORTY WHALE INTEL\n#{tip_id} {parts[0]}\nMarket: {parts[1]}\nSelection: {parts[2]}{odds_text}\nStatus: PAPER TEST"
    await update.message.reply_text(f"Selection #{tip_id} saved. {count+1}/5 used today.")
    if CHANNEL_ID:
        try:
            await context.bot.send_message(chat_id=CHANNEL_ID, text=post)
        except Exception as e:
            log.exception("Channel post failed: %s", e)
            await update.message.reply_text("Saved, but channel posting failed. Check bot admin rights and TELEGRAM_CHANNEL_ID.")

async def settle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("Admin access required.")
        return
    if len(context.args) != 2 or context.args[1].upper() not in {"WIN", "LOSS", "VOID"}:
        await update.message.reply_text("Format: /settle ID WIN|LOSS|VOID")
        return
    try:
        tip_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    conn = db()
    cur = conn.execute("UPDATE tips SET result=? WHERE id=?", (context.args[1].upper(), tip_id))
    conn.commit()
    changed = cur.rowcount
    conn.close()
    await update.message.reply_text("Result updated." if changed else "Selection ID not found.")

async def testpost(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("Admin access required.")
        return
    if not CHANNEL_ID:
        await update.message.reply_text("TELEGRAM_CHANNEL_ID is not set in Render.")
        return
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text="🐋 SPORTY WHALE test post: channel connection is working.")
        await update.message.reply_text("Test post sent. Check your channel.")
    except Exception as e:
        log.exception("Test post failed")
        await update.message.reply_text(f"Test post failed: {e}")

def main():
    if not TOKEN:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN environment variable.")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("id", id_cmd))
    app.add_handler(CommandHandler("tips", tips))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("addtip", addtip))
    app.add_handler(CommandHandler("settle", settle))
    app.add_handler(CommandHandler("testpost", testpost))
    log.info("SPORTY WHALE bot starting with Telegram polling")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
