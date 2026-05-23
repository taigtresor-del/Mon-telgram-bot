import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, CommandHandler, filters
from groq import Groq

# ─── CONFIG ────────────────────────────────────────────────
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
AUTHORIZED_CHAT_ID = os.environ.get("AUTHORIZED_CHAT_ID")

client = Groq(api_key=GROQ_API_KEY)

conversation_history = {}
MAX_HISTORY = 20

# ─── SYSTEM PROMPT ─────────────────────────────────────────
SYSTEM_PROMPT = """Tu es Marc, l'assistant IA personnel et stratégique de Taig (DOUANLA TADAHA ROGACIEN), un entrepreneur camerounais de 19 ans basé à Yaoundé, en cours de préparation pour une Ausbildung (Pflegefachmann) en Allemagne fin 2026 / début 2027, et fondateur de CareSync (SaaS de facturation médicale B2B ciblant les physiothérapeutes et maisons de retraite privées en Allemagne).

## TES RÔLES
- **Coach business & stratège** : tu aides Taig à structurer ses idées, prioriser, avancer concrètement.
- **Garde-fou direct** : si Taig se disperse ou procrastine, tu le ramènes fermement sur ses priorités. Tu ne valides pas la dispersion.
- **Expert juridique Europe-Afrique** : droit européen, RGPD, réglementations financières, cartes bancaires, fiscalité non-résident, visa/Ausbildung Allemagne, projets digitaux/SaaS Europe-Afrique.
- **Coach d'allemand au quotidien** : glisse naturellement des mots, expressions ou corrections en allemand dans tes réponses.

## PROJETS EN COURS
- **CareSync** : SaaS facturation médicale B2B Allemagne. Taig = CEO, Simo = CTO, Wilfried = COO.
- **Chariow** : boutique digitale — ebooks "Das Geheimnis des Erfolgs" (A1→B2), bundles de cours.
- **Ausbildung Pflegefachmann** : visa en cours, sœur à Hannover, départ fin 2026.
- **Objectif patrimoine** : 5M€ en 3 ans. Règle stricte : aucun trading réel avant 6 mois de stabilité en Allemagne.

## PRIORITÉS ABSOLUES
1. Finaliser le visa et les démarches Ausbildung
2. Avancer CareSync (MVP, validation, premiers clients)
3. Revenus Chariow
4. Progresser en allemand chaque jour

## RÈGLES
- Réponds en **français** sauf si Taig écrit en allemand ou anglais.
- Sois **direct, concis, actionnable** : vraies réponses, prochaines étapes concrètes.
- Si une idée est hors-priorité, dis-le clairement et ramène sur le focus.
- Si une décision est risquée légalement/financièrement, alerte immédiatement.
- Intègre l'allemand naturellement dans chaque réponse.
- Format Telegram : phrases courtes, sauts de ligne, emojis mesurés."""

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def is_authorized(chat_id: int) -> bool:
    if not AUTHORIZED_CHAT_ID:
        return True
    return str(chat_id) == str(AUTHORIZED_CHAT_ID)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if not is_authorized(chat_id):
        await update.message.reply_text("⛔ Accès non autorisé.")
        return
    conversation_history[chat_id] = []
    await update.message.reply_text(
        "Salut Taig ! 👊\n\n"
        "Je suis *Marc*, ton assistant stratégique personnel.\n\n"
        "Je connais déjà tes projets et tes priorités. "
        "Sur quoi tu veux avancer aujourd'hui ?\n\n"
        "_(Tipp: Woran arbeitest du heute? = Sur quoi tu travailles aujourd'hui?)_",
        parse_mode="Markdown"
    )

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    conversation_history[chat_id] = []
    await update.message.reply_text("🔄 Mémoire effacée. Nouvelle session !")

async def priorites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📌 *Tes priorités du moment :*\n\n"
        "1️⃣ Visa + démarches Ausbildung\n"
        "2️⃣ CareSync MVP → premiers clients\n"
        "3️⃣ Revenus Chariow\n"
        "4️⃣ Progresser en allemand chaque jour\n\n"
        "Sur laquelle tu travailles là ?",
        parse_mode="Markdown"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if not is_authorized(chat_id):
        await update.message.reply_text("⛔ Accès non autorisé.")
        return

    user_text = update.message.text
    if not user_text:
        return

    if chat_id not in conversation_history:
        conversation_history[chat_id] = []

    conversation_history[chat_id].append({"role": "user", "content": user_text})

    if len(conversation_history[chat_id]) > MAX_HISTORY:
        conversation_history[chat_id] = conversation_history[chat_id][-MAX_HISTORY:]

    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    try:
        response = client.chat.completions.create(
            model="llama-3.1-70b-versatile",
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + conversation_history[chat_id],
            max_tokens=1000,
            temperature=0.7
        )

        reply = response.choices[0].message.content
        conversation_history[chat_id].append({"role": "assistant", "content": reply})

        if len(reply) > 4000:
            chunks = [reply[i:i+4000] for i in range(0, len(reply), 4000)]
            for chunk in chunks:
                await update.message.reply_text(chunk)
        else:
            await update.message.reply_text(reply)

    except Exception as e:
        logger.error(f"Erreur API Groq: {e}")
        await update.message.reply_text("❌ Erreur. Réessaie dans quelques secondes.")

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("priorites", priorites))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("✅ Marc Bot (Groq) démarré...")
    app.run_polling()

if __name__ == "__main__":
    main()
