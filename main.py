import discord
from discord import app_commands, ui
import json
import os

BOT_TOKEN = ""

AUTHORIZED_USER_IDS = [
    23470093248,
    1233498980,
]

SPECIAL_ACCESS_PAIRS = {
    8237492734987: 9273429347
}

intents = discord.Intents.default()

class HimitsuBot(discord.Client):
    def __init__(self, *, intents: discord.Intents):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.secrets_db_file = "secrets_db.json"
        self.secrets_data = self.load_secrets()

    def load_secrets(self):
        if not os.path.exists(self.secrets_db_file):
            return {}
        try:
            with open(self.secrets_db_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {}

    def save_secrets(self):
        with open(self.secrets_db_file, 'w') as f:
            json.dump(self.secrets_data, f, indent=4)

    async def setup_hook(self):
        self.add_view(HimitsuView())
        await self.tree.sync()
        print('View persisten telah didaftarkan.')

bot = HimitsuBot(intents=intents)
tree = bot.tree

class HimitsuView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @ui.button(label="Open Secret", style=discord.ButtonStyle.primary, custom_id="reveal_himitsu_button_ephemeral")
    async def reveal_himitsu(self, interaction: discord.Interaction, button: ui.Button):
        bot_instance = interaction.client
        
        secret_data = bot_instance.secrets_data.get(str(interaction.message.id))

        if not secret_data:
            await interaction.response.send_message(
                "Maaf, data rahasia untuk pesan ini tidak ditemukan (mungkin dari versi bot yang lama).", 
                ephemeral=True
            )
            return

        author_id = secret_data.get("author_id")
        
        authorized_ids = AUTHORIZED_USER_IDS.copy()
        if author_id in SPECIAL_ACCESS_PAIRS:
            authorized_ids.append(SPECIAL_ACCESS_PAIRS[author_id])
        
        if interaction.user.id not in authorized_ids:
            await interaction.response.send_message(
                "Kamu tidak memiliki izin.", 
                ephemeral=True
            )
            return
        
        text = secret_data.get("text")
        attachment_url = secret_data.get("attachment_url")

        parts = []
        if text:
            parts.append(text)
        if attachment_url:
            parts.append(attachment_url)
        
        content_message = "\n".join(parts) if parts else "Tidak ada konten rahasia di sini."
        
        await interaction.response.send_message(content_message, ephemeral=True)

@tree.command(name="himitsu", description="Kirim rahasia (teks/gambar/video) dengan tombol privat.")
@app_commands.describe(
    teks="Teks rahasia yang ingin kamu sembunyikan (opsional).",
    file="File gambar atau video yang ingin kamu sembunyikan (opsional)."
)
async def himitsu(interaction: discord.Interaction, teks: str | None = None, file: discord.Attachment | None = None):
    if not teks and not file:
        await interaction.response.send_message("Kamu harus menyertakan sebuah teks atau sebuah file.", ephemeral=True)
        return
    
    file_url = file.url if file else None
    
    view = HimitsuView()
    
    await interaction.response.send_message(f"Sebuah rahasia dari <@{interaction.user.id}> telah dibuat. Klik untuk membuka.", view=view)
    
    message = await interaction.original_response()

    bot.secrets_data[str(message.id)] = {
        "text": teks,
        "attachment_url": file_url,
        "author_id": interaction.user.id
    }
    bot.save_secrets()


admin_group = app_commands.Group(name="admin", description="Perintah untuk mengelola bot.")

@admin_group.command(name="list_user", description="Lihat semua user yang diizinkan membuka rahasia.")
@app_commands.checks.has_permissions(administrator=True)
async def list_users(interaction: discord.Interaction):
    if not AUTHORIZED_USER_IDS:
        await interaction.response.send_message("Saat ini tidak ada user yang diizinkan di dalam kode.", ephemeral=True)
        return
        
    user_mentions = [f"<@{user_id}>" for user_id in AUTHORIZED_USER_IDS]
    message = "Daftar User yang Diizinkan:\n" + "\n".join(user_mentions)
    
    if SPECIAL_ACCESS_PAIRS:
        message += "\n\nPasangan Akses Khusus:\n"
        processed_pairs = set()
        for user1, user2 in SPECIAL_ACCESS_PAIRS.items():
            pair = tuple(sorted((user1, user2)))
            if pair not in processed_pairs:
                message += f"<@{user1}> ↔ <@{user2}>\n"
                processed_pairs.add(pair)
    
    await interaction.response.send_message(message, ephemeral=True)

tree.add_command(admin_group)

@bot.event
async def on_ready():
    print(f'Bot telah login sebagai {bot.user}')
    print('Bot siap digunakan.')

bot.run(BOT_TOKEN)