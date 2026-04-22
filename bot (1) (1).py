import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

# ============================================================
# CONFIGURATION — Yahan apni details daalo
# ============================================================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8724269941:AAHjH041okeTLgWdzQN59emuWX8alVAWPy0")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8434102068"))

# Courses aur unke Telegram invite links
COURSES = {
    "trading_master": {
        "name": "Trading Master Class",
        "price": 99,
        "invite_link": "https://t.me/+RtmUkpoakE4zYWU1"
    }
    # Aage aur courses add karna ho to yahan karo:
    # "course_2": {
    #     "name": "Course 2 Name",
    #     "price": 199,
    #     "invite_link": "https://t.me/+YOURCHANNEL"
    # }
}
# ============================================================

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Pending payments store (in-memory)
pending_payments = {}
payment_counter = 0

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot start karne par message"""
    user = update.effective_user
    
    if user.id == ADMIN_ID:
        await update.message.reply_text(
            "👑 *Admin Panel Active!*\n\n"
            "Jab koi payment karta hai, mujhe notification aayega.\n\n"
            "Commands:\n"
            "• /pending — Sab pending payments dekho\n"
            "• /stats — Statistics dekho",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text(
            "🎓 *Trading Master Class Bot*\n\n"
            "Namaste! Payment karne ke liye website visit karo.\n"
            "Payment ke baad yahan access milega.\n\n"
            "Koi problem ho to admin se contact karo.",
            parse_mode='Markdown'
        )

async def pending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Pending payments list"""
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Sirf admin ke liye!")
        return
    
    if not pending_payments:
        await update.message.reply_text("✅ Koi pending payment nahi hai!")
        return
    
    msg = "📋 *Pending Payments:*\n\n"
    for pid, p in pending_payments.items():
        msg += f"• ID: `{pid}`\n  👤 {p['name']} | 📱 {p['telegram']} | 🔖 {p['txn']}\n\n"
    
    await update.message.reply_text(msg, parse_mode='Markdown')

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Statistics"""
    if update.effective_user.id != ADMIN_ID:
        return
    
    await update.message.reply_text(
        f"📊 *Stats:*\n\n"
        f"• Total Payments Received: {payment_counter}\n"
        f"• Pending Approvals: {len(pending_payments)}\n",
        parse_mode='Markdown'
    )

async def new_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Website se naya payment notification aane par"""
    # Ye function website se directly call hota hai
    # Bot notification receive karta hai aur admin ko buttons bhejta hai
    pass

async def handle_admin_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin ke messages handle karo"""
    if update.effective_user.id != ADMIN_ID:
        return
    
    text = update.message.text
    
    # Format: /send @username ya phone
    if text.startswith('/send '):
        parts = text.split(' ', 1)
        if len(parts) < 2:
            await update.message.reply_text("Usage: /send @username")
            return
        
        recipient = parts[1].strip()
        await send_course_link(update, context, recipient, "trading_master")

async def send_course_link(update, context, recipient, course_key):
    """Course link bhejo"""
    if course_key not in COURSES:
        await update.message.reply_text("❌ Course nahi mila!")
        return
    
    course = COURSES[course_key]
    invite_link = course['invite_link']
    
    # Agar username hai to directly message karo
    success_msg = (
        f"✅ *Link Ready!*\n\n"
        f"Course: {course['name']}\n"
        f"Link: {invite_link}\n\n"
        f"Manually is link ko {recipient} ko bhejo Telegram pe."
    )
    
    await update.message.reply_text(success_msg, parse_mode='Markdown')

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inline button callbacks"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data.startswith("approve_"):
        payment_id = data.replace("approve_", "")
        
        if payment_id not in pending_payments:
            await query.edit_message_text("❌ Payment already processed ya nahi mili!")
            return
        
        payment = pending_payments[payment_id]
        course = COURSES.get(payment.get('course', 'trading_master'))
        
        if not course:
            await query.edit_message_text("❌ Course nahi mila!")
            return
        
        invite_link = course['invite_link']
        
        # Payment approve karke link show karo
        msg = (
            f"✅ *APPROVED!*\n\n"
            f"👤 Name: {payment['name']}\n"
            f"📱 Telegram: {payment['telegram']}\n"
            f"📚 Course: {course['name']}\n\n"
            f"🔗 *Invite Link:*\n`{invite_link}`\n\n"
            f"⬆️ Ye link copy karke {payment['telegram']} ko manually bhejo Telegram pe!"
        )
        
        del pending_payments[payment_id]
        await query.edit_message_text(msg, parse_mode='Markdown')
    
    elif data.startswith("reject_"):
        payment_id = data.replace("reject_", "")
        
        if payment_id in pending_payments:
            payment = pending_payments[payment_id]
            del pending_payments[payment_id]
            
            await query.edit_message_text(
                f"❌ *REJECTED*\n\n"
                f"👤 {payment['name']} | TXN: {payment['txn']}\n\n"
                f"Payment nahi mili ya fake thi.",
                parse_mode='Markdown'
            )
        else:
            await query.edit_message_text("Already processed!")

async def handle_website_notification(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Website se payment notification handle karo"""
    global payment_counter
    
    # Check karo ki message admin ko aaya hai
    if update.effective_user.id != ADMIN_ID:
        return
    
    text = update.message.text
    
    # Website directly admin ko message bhejti hai
    # Hum uske neeche approve/reject buttons add karte hain
    if "NEW PAYMENT RECEIVED" in text:
        payment_counter += 1
        payment_id = str(payment_counter)
        
        # Parse details from message
        lines = text.split('\n')
        name = ""
        telegram = ""
        txn = ""
        
        for line in lines:
            if "Name:" in line:
                name = line.split("Name:")[-1].strip()
            elif "Telegram:" in line:
                telegram = line.split("Telegram:")[-1].strip()
            elif "Transaction ID:" in line:
                txn = line.split("Transaction ID:")[-1].strip()
        
        pending_payments[payment_id] = {
            "name": name,
            "telegram": telegram,
            "txn": txn,
            "course": "trading_master"
        }
        
        keyboard = [
            [
                InlineKeyboardButton("✅ APPROVE — Link Bhejo", callback_data=f"approve_{payment_id}"),
                InlineKeyboardButton("❌ REJECT", callback_data=f"reject_{payment_id}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"⚡ *Quick Action — Payment #{payment_id}*\n\nApprove karo to invite link milega:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

def main():
    """Bot start karo"""
    print("🤖 Trading Master Class Bot starting...")
    print(f"👑 Admin ID: {ADMIN_ID}")
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("pending", pending))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CallbackQueryHandler(button_callback))
    app.add_handler(MessageHandler(
        filters.TEXT & filters.User(ADMIN_ID),
        handle_website_notification
    ))
    
    print("✅ Bot is running! Press Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
