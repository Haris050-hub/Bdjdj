import discord
import requests
import json
import re

# --- CONFIGURATION ---
TOKEN = 'YOUR_DISCORD_BOT_TOKEN'
AUTHORIZED_USER_ID = 931439270454001695
LLAMA_API_URL = "http://localhost:11434/api/generate" # Ollama URL

# Setup intents
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

client = discord.Client(intents=intents)

# --- AI BRAIN PROMPT (J.A.R.V.I.S LOGIC) ---
# Ye prompt Llama ko sikhata hai ki usko react kaise karna hai
SYSTEM_PROMPT = """Tum ek highly advanced AI Discord bot ho. Tum sirf apne owner (ID 931439270454001695) ki instructions follow karte ho.
Tumhara kaam owner ke messages samajhna aur backend ko action batana hai.
Hamesha sirf aur sirf valid JSON format mein reply dena. Koi aur text mat likhna.

Available actions: "chat", "member_count", "kick", "ban", "mute"

JSON structure aisi honi chahiye:
{
    "action": "<action_name>",
    "reply": "<Owner ke liye message/reply>",
    "target_id": "<Agar kisi user ko nikalna/mute karna ho toh uski sirf numerical ID, warna null>"
}

Rules:
1. Agar owner normal baat kare, toh action "chat" do.
2. Agar owner server ke members ki taidad (count) puche, toh action "member_count" do.
3. Agar owner kisi ko kick, ban, ya mute karne ko bole, toh message mein se user ID dhundo aur "target_id" mein dalo.
"""

@client.event
async def on_ready():
    print(f'System Online: {client.user} is ready to serve.')

@client.event
async def on_message(message):
    # Ignore self messages and messages from anyone except the owner
    if message.author == client.user or message.author.id != AUTHORIZED_USER_ID:
        return

    async with message.channel.typing():
        # Help AI easily identify mentions
        mentioned_ids = [str(user.id) for user in message.mentions]
        context_text = f"Owner Message: {message.content}\nExtracted Mentions: {mentioned_ids}"

        # Send to Llama (Ollama API)
        payload = {
            "model": "llama3",
            "prompt": context_text,
            "system": SYSTEM_PROMPT,
            "stream": False,
            "format": "json" # Llama ko force karta hai sirf JSON output dene ke liye
        }

        try:
            response = requests.post(LLAMA_API_URL, json=payload)
            ai_output = response.json().get("response", "{}")
            
            # AI ke JSON "dimag" ko parse karna
            data = json.loads(ai_output)
            action = data.get("action", "chat")
            reply_text = data.get("reply", "Yes Sir.")
            target_id = data.get("target_id")

            # --- AI NE JO SOCHA HAI USKO EXECUTE KARNA ---

            if action == "member_count":
                count = message.guild.member_count
                await message.reply(f"Sir, mere hisab se server mein total **{count}** members hain. \n*(AI Reply: {reply_text})*")
            
            elif action in ["kick", "ban", "mute"]:
                if not target_id:
                    await message.reply("Sir, main samajh gaya aap action lena chahte hain, par aapne kisi ko tag (mention) nahi kiya.")
                    return
                
                # Extract clean numbers just in case AI messes up the ID
                clean_id = int(re.sub(r'\D', '', str(target_id)))
                member = message.guild.get_member(clean_id)
                
                if not member:
                    await message.reply(f"Sir, ye user ID ({clean_id}) server mein nahi mili.")
                    return

                # Perform the specific moderation task
                if action == "kick":
                    await member.kick(reason="Owner ordered via AI")
                    await message.reply(reply_text)
                
                elif action == "ban":
                    await member.ban(reason="Owner ordered via AI")
                    await message.reply(reply_text)

                elif action == "mute":
                    role = discord.utils.get(message.guild.roles, name="Muted")
                    if role:
                        await member.add_roles(role)
                        await message.reply(reply_text)
                    else:
                        await message.reply("Sir, server mein 'Muted' naam ka koi role nahi bana hua, isliye mute nahi kar paaya.")

            else:
                # Agar koi action nahi hai, toh bas normal baat chit karo
                await message.reply(reply_text)

        except json.JSONDecodeError:
            await message.reply("Error: Mera AI brain is waqt thoda confuse ho gaya hai. (JSON Format Issue)")
        except Exception as e:
            await message.reply(f"System Error: Llama connect nahi ho pa raha. Details: {e}")

client.run(TOKEN)
          
