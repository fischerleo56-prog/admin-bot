import os
from datetime import timedelta

import discord
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()

from web import starte_web  # erst nach load_dotenv importieren

TOKEN = os.getenv("DISCORD_TOKEN")

class NurAdmins(app_commands.CommandTree):
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.guild and interaction.permissions.administrator:
            return True
        await interaction.response.send_message("Nur Admins dürfen das.", ephemeral=True)
        return False


class AdminBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True  # für die Mitgliederliste im Dashboard
        super().__init__(intents=intents, status=discord.Status.invisible)
        self.tree = NurAdmins(self)
        self.wunsch_status = discord.Status.invisible  # im Dashboard änderbar

    async def setup_hook(self):
        for befehl in self.tree.get_commands():
            befehl.default_permissions = discord.Permissions(administrator=True)
            befehl.guild_only = True
        await self.tree.sync()
        await starte_web(self)

    async def on_ready(self):
        await self.change_presence(status=self.wunsch_status)  # nach Reconnect wiederherstellen
        print(f"Online als {self.user}")


bot = AdminBot()
tree = bot.tree


async def ok(i: discord.Interaction, text: str):
    await i.response.send_message(text, ephemeral=True)


# ---------- Mitglieder ----------
@tree.command(description="Mitglied kicken")
async def kick(i: discord.Interaction, user: discord.Member, grund: str = "Kein Grund"):
    await user.kick(reason=grund)
    await ok(i, f"{user} wurde gekickt.")


@tree.command(description="Mitglied bannen")
async def ban(i: discord.Interaction, user: discord.Member, grund: str = "Kein Grund"):
    await user.ban(reason=grund)
    await ok(i, f"{user} wurde gebannt.")


@tree.command(description="User per ID entbannen")
async def unban(i: discord.Interaction, user_id: str):
    await i.guild.unban(discord.Object(id=int(user_id)))
    await ok(i, "Entbannt.")


@tree.command(description="Timeout in Minuten (0 = aufheben)")
async def timeout(i: discord.Interaction, user: discord.Member,
                  minuten: app_commands.Range[int, 0, 40320]):
    await user.timeout(timedelta(minutes=minuten) if minuten else None)
    await ok(i, f"Timeout für {user}: {minuten} Minuten.")


@tree.command(description="Nickname ändern")
async def nick(i: discord.Interaction, user: discord.Member, name: str):
    await user.edit(nick=name)
    await ok(i, "Nickname geändert.")


# ---------- Rollen ----------
@tree.command(description="Neue Rolle erstellen")
async def rolle_neu(i: discord.Interaction, name: str):
    rolle = await i.guild.create_role(name=name)
    await ok(i, f"Rolle {rolle.mention} erstellt.")


@tree.command(description="Rolle vergeben")
async def rolle_geben(i: discord.Interaction, user: discord.Member, rolle: discord.Role):
    await user.add_roles(rolle)
    await ok(i, f"{user} hat jetzt {rolle.name}.")


@tree.command(description="Rolle entfernen")
async def rolle_nehmen(i: discord.Interaction, user: discord.Member, rolle: discord.Role):
    await user.remove_roles(rolle)
    await ok(i, f"{rolle.name} entfernt.")


@tree.command(description="Rolle löschen")
async def rolle_weg(i: discord.Interaction, rolle: discord.Role):
    name = rolle.name
    await rolle.delete()
    await ok(i, f"Rolle {name} gelöscht.")


# ---------- Kanäle ----------
@tree.command(description="Textkanal erstellen")
async def kanal_neu(i: discord.Interaction, name: str,
                    kategorie: discord.CategoryChannel | None = None):
    kanal = await i.guild.create_text_channel(name, category=kategorie)
    await ok(i, f"{kanal.mention} erstellt.")


@tree.command(description="Sprachkanal erstellen")
async def voice_neu(i: discord.Interaction, name: str):
    await i.guild.create_voice_channel(name)
    await ok(i, "Sprachkanal erstellt.")


@tree.command(description="Einen Kanal löschen")
async def kanal_weg(i: discord.Interaction, kanal: discord.abc.GuildChannel):
    await ok(i, f"Lösche {kanal.name} ...")
    await kanal.delete()


@tree.command(description="Diesen Kanal sperren oder entsperren")
async def sperren(i: discord.Interaction, gesperrt: bool):
    regeln = i.channel.overwrites_for(i.guild.default_role)
    regeln.send_messages = False if gesperrt else None
    await i.channel.set_permissions(i.guild.default_role, overwrite=regeln)
    await ok(i, "Gesperrt." if gesperrt else "Entsperrt.")


@tree.command(description="Slowmode in Sekunden")
async def slowmode(i: discord.Interaction, sekunden: app_commands.Range[int, 0, 21600]):
    await i.channel.edit(slowmode_delay=sekunden)
    await ok(i, f"Slowmode: {sekunden}s")


@tree.command(description="Nachrichten löschen (max. 100)")
async def clear(i: discord.Interaction, anzahl: app_commands.Range[int, 1, 100]):
    await i.response.defer(ephemeral=True)
    weg = await i.channel.purge(limit=anzahl)
    await i.followup.send(f"{len(weg)} Nachrichten gelöscht.", ephemeral=True)


# ---------- Sonstiges ----------
@tree.command(description="Als Bot schreiben")
async def say(i: discord.Interaction, text: str):
    await i.channel.send(text)
    await ok(i, "Gesendet.")


@tree.command(description="Server umbenennen")
async def servername(i: discord.Interaction, name: str):
    await i.guild.edit(name=name)
    await ok(i, "Servername geändert.")


@tree.command(description="Infos zum Server")
async def serverinfo(i: discord.Interaction):
    g = i.guild
    await ok(i, f"**{g.name}**\nMitglieder: {g.member_count}\n"
                f"Kanäle: {len(g.channels)}\nRollen: {len(g.roles)}")


@tree.error
async def fehler(i: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.CheckFailure):
        return
    print(error)
    text = "Hat nicht geklappt. Prüfe Bot-Rechte und Rollen-Reihenfolge."
    if i.response.is_done():
        await i.followup.send(text, ephemeral=True)
    else:
        await ok(i, text)


print("Admin-Bot Version 5 startet", flush=True)

if not TOKEN:
    raise SystemExit("Bitte DISCORD_TOKEN eintragen (Railway: Variables).")

bot.run(TOKEN)
