import discord
from discord.ext import commands
from discord import app_commands
from collections import deque, defaultdict
import datetime
import asyncio

intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

# Heist info with min and max players
heists = {
    "Fleeca Job": {"min": 2, "max": 2},
    "The Humane Labs Raid": {"min": 4, "max": 4},
    "The Pacific Standard": {"min": 4, "max": 4},
    "Series A Funding": {"min": 4, "max": 4},
    "The Prison Break": {"min": 4, "max": 4},
    "Doomsday": {"min": 2, "max": 4},
    "Cayo Perico": {"min": 2, "max": 4},
    "Diamond Casino": {"min": 2, "max": 4}
}

# Alias mapping for heist names (case-insensitive keys)
heist_aliases = {
    "fj": "Fleeca Job",
    "hlr": "The Humane Labs Raid",
    "ps": "The Pacific Standard",
    "sf": "Series A Funding",
    "pb": "The Prison Break",
    "dd": "Doomsday",
    "cp": "Cayo Perico",
    "dc": "Diamond Casino"
}

# Lobbies and queues
active_heist_lobbies_by_message_id = {}
motorcycle_queue = deque()
current_selling = None

# Define the BOT's main GIF URL and Avatar URL
# Todo: Replace with your actual asset URLs before running locally
BOT_GIF_URL = "YOUR_MAIN_GIF_URL_HERE"
BOT_AVATAR_URL = "YOUR_BOT_AVATAR_URL_HERE"

# Specific GIF URLs for various responses
HEIST_LOBBY_CREATED_GIF = "https://cdn.discordapp.com/attachments/858290646959652874/1388497066082439218/c6c1a2b60e0f3c29f758c294b56fe2c1.gif?ex=68613229&is=685fe0a9&hm=8ae021798a5b38dce7f99a4ed4d9fab5c78544e570b27ec3944ab790ccbabdec&"
MOTORCYCLE_QUEUE_WAITING_GIF = "https://cdn.discordapp.com/attachments/858290646959652874/1388497066564780174/b79b076e1dcf686f8c73597d0eb98fb4.gif?ex=68613229&is=685fe0a9&hm=3081a458d1dc49a5db309998f0c25451401c67717a43a14b6dbe8d37291f18c0&"
SALES_IN_PROGRESS_GIF = "https://cdn.discordapp.com/attachments/858290646959652874/1388497065692233758/3fe58bcee7608672b285ecf2ca3d91c0.gif?ex=68613229&is=685fe0a9&hm=8224dbd317c8e1356deddf91e2696f49d6693f9224e93f90501fb2b373dec8a5&"

# General purpose GIFs for success, error, and clearing actions
GENERIC_SUCCESS_GIF = "https://i.pinimg.com/originals/70/a5/52/70a552e8e955049c8587b2d7606cd6a6.gif"
GENERIC_ERROR_GIF = "https://i.pinimg.com/originals/8a/1c/3d/8a1c3daaa7a6fc87cf7d29c802ab12af.gif"
GENERIC_CLEAR_GIF = "https://cdn.discordapp.com/attachments/858290646959652874/1388497064786395239/94b9c64e1c5d912bcfd3db9c6f988b15.gif?ex=68613229&is=685fe0a9&hm=938db109a38f55a60ec77f4042fe6c1538b638de419afa3c60b1ce1a38f0c251&"

# Specific GIFs for status commands
HEIST_LOBBIES_ACTIVE_GIF = "https://cdn.discordapp.com/attachments/858290646959652874/1388497064287014923/382978fee601e09a59a05a8eb5e84a3e.gif?ex=68613229&is=685fe0a9&hm=50329f608124d899657bbc51d06f50413992f68714cd8a46bcde88dfc9c95cda&"
MOTO_STATUS_ACTIVE_GIF = "https://cdn.discordapp.com/attachments/858290646959652874/1388497064287014923/382978fee601e09a59a05a8eb5e84a3e.gif?ex=68613229&is=685fe0a9&hm=50329f608124d899657bbc51d06f50413992f68714cd8a46bcde88dfc9c95cda&"


@bot.event
async def on_ready():
    """
    Event handler that runs when the bot is ready and logged in.
    It attempts to sync slash commands globally.
    """
    print(f'Logged in as {bot.user.name}')
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} commands globally.")
    except Exception as e:
        print(f"Error syncing commands: {e}")

def create_base_embed(title, description=None, color=0x2b2d31, image_url=None):
    """
    Helper function to create a consistent base style for Discord embeds.
    Includes bot author, thumbnail, and optional image.
    """
    embed = discord.Embed(
        title=title,
        description=description,
        color=color,
        timestamp=datetime.datetime.now()
    )
    embed.set_author(name="Heist Bot", icon_url=BOT_AVATAR_URL)
    embed.set_thumbnail(url=BOT_GIF_URL)
    if image_url:
        embed.set_image(url=image_url)
    return embed

# --- Heist Lobby Auto-Closure Task ---
async def auto_close_heist_lobby(message_id, channel_id, heist_name):
    """
    Automatically closes a heist lobby after a 15-minute period if it was successfully created.
    """
    await asyncio.sleep(900) # 15 minutes

    if message_id in active_heist_lobbies_by_message_id:
        lobby_data = active_heist_lobbies_by_message_id.pop(message_id)

        try:
            channel = bot.get_channel(channel_id)
            if not channel:
                channel = await bot.fetch_channel(channel_id)

            message = await channel.fetch_message(message_id)
            embed = message.embeds[0]

            embed.description = f"The **{heist_name}** lobby has automatically closed after 15 minutes."
            embed.color = discord.Color.dark_grey()
            embed.set_field_at(0, name="Status", value="Closed (Auto-timed out)", inline=False)
            embed.set_image(url=GENERIC_CLEAR_GIF)

            await message.edit(embed=embed)
            await channel.send(f"The **{heist_name}** lobby (message: {message.jump_url}) has automatically closed.", delete_after=60)
        except discord.NotFound:
            print(f"Message {message_id} not found for auto-closing lobby. Already deleted?")
        except Exception as e:
            print(f"Error auto-closing lobby {message_id}: {e}")

# --- SLASH COMMANDS ---

@bot.tree.command(name="startheist", description="Starts a new heist lobby for a specified heist.")
@app_commands.describe(heist_name="The name of the heist (e.g., Cayo Perico)")
async def startheist(interaction: discord.Interaction, heist_name: str):
    """
    Starts a new heist lobby. Users can react to join.
    """
    original_heist_name = heist_name.strip()
    normalized_heist_name = original_heist_name.lower()

    if normalized_heist_name in heist_aliases:
        full_heist_name = heist_aliases[normalized_heist_name]
    elif original_heist_name in heists:
        full_heist_name = original_heist_name
    else:
        embed = create_base_embed("Error", f"Invalid heist name. Please choose from: {', '.join(heists.keys())} or use a valid alias.",
                                  color=discord.Color.red(), image_url=GENERIC_ERROR_GIF)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    heist_config = heists[full_heist_name]
    min_players = heist_config["min"]
    max_players = heist_config["max"]

    new_lobby_data = {
        'heist_name': full_heist_name,
        'message': None,
        'players': [],
        'min_players': min_players,
        'max_players': max_players,
        'status': 'gathering',
        'creation_time': datetime.datetime.now()
    }

    embed = create_base_embed(
        title=f"{full_heist_name} Lobby Created",
        description=f"React with ✅ to join this lobby (Min {min_players}, Max {max_players} players).",
        image_url=HEIST_LOBBY_CREATED_GIF
    )
    embed.add_field(name="Current Players", value="No one yet!", inline=False)

    await interaction.response.send_message(embed=embed)
    message = await interaction.original_response()
    new_lobby_data['message'] = message
    active_heist_lobbies_by_message_id[message.id] = new_lobby_data
    await message.add_reaction('✅')

    def check(reaction, user):
        return (
            reaction.message.id == message.id and
            str(reaction.emoji) == '✅' and
            user != bot.user and
            user not in new_lobby_data['players']
        )

    try:
        while len(new_lobby_data['players']) < max_players:
            reaction, user = await bot.wait_for('reaction_add', timeout=180.0, check=check)
            new_lobby_data['players'].append(user)
            players_list = ", ".join(p.display_name for p in new_lobby_data['players'])
            embed.set_field_at(0, name="Current Players", value=f"{players_list} ({len(new_lobby_data['players'])}/{max_players})", inline=False)
            await message.edit(embed=embed)
            if len(new_lobby_data['players']) == max_players:
                break
    except asyncio.TimeoutError:
        pass

    current_players_count = len(new_lobby_data['players'])

    if current_players_count >= min_players:
        new_lobby_data['status'] = 'active'
        players_list = ", ".join(p.display_name for p in new_lobby_data['players'])
        embed.set_field_at(0, name="Current Players", value=f"{players_list} ({current_players_count}/{max_players} players)", inline=False)
        embed.description = (
            f"**Lobby for {full_heist_name} is active!** "
            f"Starting with {current_players_count} players (Min {min_players} met). "
            f"This lobby will automatically close in 15 minutes."
        )
        embed.color = discord.Color.green()
        embed.set_image(url=HEIST_LOBBY_CREATED_GIF)
        await message.edit(embed=embed)
        await interaction.followup.send(f"The **{full_heist_name}** lobby is now active! It will automatically close in 15 minutes.", ephemeral=False)

        bot.loop.create_task(
            auto_close_heist_lobby(message.id, message.channel.id, new_lobby_data['heist_name'])
        )
    else:
        if message.id in active_heist_lobbies_by_message_id:
            del active_heist_lobbies_by_message_id[message.id]

        players_list = ", ".join(p.display_name for p in new_lobby_data['players']) if new_lobby_data['players'] else 'No one joined.'
        embed.set_field_at(0, name="Players Joined", value=f"{players_list} ({current_players_count}/{max_players} players)", inline=False)
        embed.description = (
            f"Lobby for **{full_heist_name}** closed due to inactivity or not enough players "
            f"(needed {min_players}, got {current_players_count})."
        )
        embed.color = discord.Color.red()
        embed.set_image(url=GENERIC_ERROR_GIF)
        await message.edit(embed=embed)
        await interaction.followup.send(f"The **{full_heist_name}** lobby has closed due to inactivity or not enough players.", ephemeral=False)

@bot.tree.command(name="showlobbies", description="Displays all currently active heist lobbies.")
async def showlobbies(interaction: discord.Interaction):
    embed = create_base_embed("Active Heist Lobbies")

    if not active_heist_lobbies_by_message_id:
        embed.description = "No active lobbies."
        embed.set_image(url=GENERIC_ERROR_GIF)
    else:
        found_active_lobby = False
        for lobby_id, lobby_data in list(active_heist_lobbies_by_message_id.items()):
            heist_name = lobby_data['heist_name']
            players = lobby_data['players']
            min_players = lobby_data['min_players']
            max_players = lobby_data['max_players']
            status = lobby_data['status']
            message = lobby_data['message']

            if not message:
                continue

            players_list = ", ".join(p.display_name for p in players) if players else 'Empty'
            
            if status == 'active':
                found_active_lobby = True
                lobby_info = (
                    f"Players: {players_list} ({len(players)}/{max_players} players)\n"
                    f"Status: **Active** (Min {min_players} met)\n"
                    f"[Jump to Lobby]({message.jump_url})"
                )
            elif status == 'gathering':
                found_active_lobby = True
                lobby_info = (
                    f"Players: {players_list} ({len(players)}/{max_players} players)\n"
                    f"Status: Gathering (Need {min_players})\n"
                    f"[Jump to Lobby]({message.jump_url})"
                )
            else:
                continue 

            embed.add_field(name=f"**{heist_name} Lobby**", value=lobby_info, inline=False)

        if found_active_lobby:
            embed.set_image(url=HEIST_LOBBIES_ACTIVE_GIF)
        else:
            embed.description = "No active lobbies."
            embed.set_image(url=GENERIC_ERROR_GIF)

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="joinmoto", description="Adds you to the Motorcycle Club sale queue.")
async def joinmoto(interaction: discord.Interaction):
    global current_selling
    user = interaction.user

    embed = create_base_embed("Motorcycle Sale Queue")

    if user in motorcycle_queue or user == current_selling:
        embed.description = f"{user.display_name}, you are already in the queue or currently selling."
        embed.color = discord.Color.red()
        embed.set_image(url=GENERIC_ERROR_GIF)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    motorcycle_queue.append(user)
    embed.description = f"{user.display_name} has been added to the Motorcycle Sale queue."

    if not current_selling:
        current_selling = motorcycle_queue.popleft()
        embed.add_field(name="Now Selling", value=f"{current_selling.display_name}", inline=False)
        embed.set_image(url=SALES_IN_PROGRESS_GIF)
        if motorcycle_queue:
            queue_list = [u.display_name for u in motorcycle_queue]
            embed.add_field(name="Next in Queue", value="\n".join(queue_list), inline=False)
        else:
            embed.add_field(name="Queue", value="Empty", inline=False)
    else:
        queue_list = [u.display_name for u in motorcycle_queue]
        embed.add_field(name="Current Seller", value=f"{current_selling.display_name}", inline=False)
        embed.add_field(name="Queue", value="\n".join(queue_list), inline=False)
        embed.set_image(url=MOTORCYCLE_QUEUE_WAITING_GIF)

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="done", description="Marks your Motorcycle Club sale as complete.")
async def done(interaction: discord.Interaction):
    global current_selling
    embed = create_base_embed("Motorcycle Sale Update")

    if interaction.user != current_selling:
        embed.description = "You are not the one currently selling."
        embed.color = discord.Color.red()
        embed.set_image(url=GENERIC_ERROR_GIF)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    embed.description = f"{current_selling.display_name} has successfully completed their sale."
    current_selling = None
    embed.set_image(url=GENERIC_SUCCESS_GIF)

    if motorcycle_queue:
        current_selling = motorcycle_queue.popleft()
        embed.add_field(name="Next up!", value=f"{current_selling.display_name} is now selling.", inline=False)
        embed.set_image(url=SALES_IN_PROGRESS_GIF)
        if motorcycle_queue:
            queue_list = [u.display_name for u in motorcycle_queue]
            embed.add_field(name="Remaining Queue", value="\n".join(queue_list), inline=False)
    else:
        embed.add_field(name="Queue Status", value="The queue is now empty.", inline=False)
        embed.set_image(url=GENERIC_SUCCESS_GIF)

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="motostatus", description="Shows who is currently selling and everyone in the Motorcycle Club sale queue.")
async def motostatus(interaction: discord.Interaction):
    embed = create_base_embed("Motorcycle Sale Status")

    selling = current_selling.display_name if current_selling else "No one currently selling."
    embed.add_field(name="Currently Selling", value=selling, inline=False)

    if motorcycle_queue or current_selling:
        queue_list = [f"{i+1}. {u.display_name}" for i, u in enumerate(motorcycle_queue)]
        if queue_list:
            embed.add_field(name="Sales Queue", value="\n".join(queue_list), inline=False)
        else:
            embed.add_field(name="Sales Queue", value="Empty", inline=False)
        embed.set_image(url=MOTO_STATUS_ACTIVE_GIF)
    else:
        embed.add_field(name="Sales Queue", value="Empty", inline=False)
        embed.set_image(url=GENERIC_ERROR_GIF)

    scheduled_sales_count = len(motorcycle_queue) + (1 if current_selling else 0)
    embed.set_footer(text=f"Currently showing {scheduled_sales_count} scheduled sale(s).")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ping", description="Checks the bot's latency (response time).")
async def ping(interaction: discord.Interaction):
    embed = create_base_embed("Pong! 🏓", description=f"Latency: {round(bot.latency * 1000)}ms")
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="clearheists", description="Clears all active heist lobbies. Use with caution!")
@app_commands.default_permissions(manage_guild=True)
async def clearheists(interaction: discord.Interaction):
    global active_heist_lobbies_by_message_id
    if not active_heist_lobbies_by_message_id:
        embed = create_base_embed(
            "Clear Heist Lobbies",
            "There are no active heist lobbies to clear.",
            color=discord.Color.orange(),
            image_url=GENERIC_ERROR_GIF
        )
        await interaction.response.send_message(embed=embed)
        return

    active_heist_lobbies_by_message_id.clear()

    embed = create_base_embed(
        "Heist Lobbies Cleared!",
        "All active heist lobbies have been successfully cleared.",
        color=discord.Color.green(),
        image_url=GENERIC_CLEAR_GIF
    )
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="leavemoto", description="Removes yourself from the Motorcycle Club sale queue.")
async def leavemoto(interaction: discord.Interaction):
    global current_selling
    user = interaction.user

    embed = create_base_embed("Leave Motorcycle Sale Queue")

    if user == current_selling:
        embed.description = f"You are currently selling. Please use `/done` when finished, or ask an admin to `/removemoto` you."
        embed.color = discord.Color.red()
        embed.set_image(url=GENERIC_ERROR_GIF)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    if user in motorcycle_queue:
        motorcycle_queue.remove(user)
        embed.description = f"{user.display_name} has been removed from the Motorcycle Sale queue."
        embed.set_image(url=GENERIC_SUCCESS_GIF)
        await interaction.response.send_message(embed=embed)
    else:
        embed.description = f"{user.display_name}, you are not in the Motorcycle Sale queue."
        embed.color = discord.Color.orange()
        embed.set_image(url=GENERIC_ERROR_GIF)
        await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="clearmoto", description="Clears all users from the Motorcycle Club sale queue.")
@app_commands.default_permissions(manage_guild=True)
async def clearmoto(interaction: discord.Interaction):
    global motorcycle_queue, current_selling

    embed = create_base_embed("Clear Motorcycle Sale Queue")

    if not motorcycle_queue and not current_selling:
        embed.description = "The Motorcycle Sale queue is already empty."
        embed.color = discord.Color.orange()
        embed.set_image(url=GENERIC_ERROR_GIF)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    cleared_count = len(motorcycle_queue) + (1 if current_selling else 0)
    motorcycle_queue.clear()
    current_selling = None

    embed.description = f"All {cleared_count} users have been cleared from the Motorcycle Sale queue."
    embed.set_image(url=GENERIC_CLEAR_GIF)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="removemoto", description="Removes a specific user from the Motorcycle Club sale queue or selling spot.")
@app_commands.describe(user_to_remove="The user to remove from the queue.")
@app_commands.default_permissions(manage_guild=True)
async def removemoto(interaction: discord.Interaction, user_to_remove: discord.Member):
    global motorcycle_queue, current_selling

    embed = create_base_embed("Remove User from Motorcycle Sale Queue")

    if user_to_remove == current_selling:
        current_selling = None
        embed.description = f"{user_to_remove.display_name} has been removed from the current selling spot."
        embed.set_image(url=GENERIC_SUCCESS_GIF)

        if motorcycle_queue:
            next_user = motorcycle_queue.popleft()
            current_selling = next_user
            embed.add_field(name="Next up!", value=f"{next_user.display_name} is now selling.", inline=False)
            embed.set_image(url=SALES_IN_PROGRESS_GIF)
        else:
            embed.add_field(name="Queue Status", value="The queue is now empty.", inline=False)
            embed.set_image(url=GENERIC_SUCCESS_GIF)

        await interaction.response.send_message(embed=embed)
        return

    if user_to_remove in motorcycle_queue:
        motorcycle_queue.remove(user_to_remove)
        embed.description = f"{user_to_remove.display_name} has been removed from the Motorcycle Sale queue."
        embed.set_image(url=GENERIC_SUCCESS_GIF)
        await interaction.response.send_message(embed=embed)
    else:
        embed.description = f"{user_to_remove.display_name} is not in the Motorcycle Sale queue."
        embed.color = discord.Color.orange()
        embed.set_image(url=GENERIC_ERROR_GIF)
        await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="help", description="Displays a list of all available commands.")
async def help_command(interaction: discord.Interaction):
    embed = create_base_embed(
        title="Available Commands",
        description="Here's a list of commands you can use with Heist Bot:"
    )

    heist_names_formatted = [f"`{name}`" for name in heists.keys()]
    heist_names_string = ", ".join(heist_names_formatted)

    embed.add_field(
        name=f"**/startheist <heist name>**",
        value=(
            f"Starts a new heist lobby. Players react to join within 3 minutes.\n"
            f"Lobby automatically closes after 15 minutes if minimum players are met.\n"
            f"Available heists: {heist_names_string}\n"
            f"Example: `/startheist Cayo Perico` or `/startheist cp`"
        ),
        inline=False
    )
    embed.add_field(
        name=f"**/showlobbies**",
        value="Displays all currently active heist lobbies with their status and player counts.",
        inline=False
    )
    embed.add_field(
        name=f"**/joinmoto**",
        value="Adds you to the Motorcycle Club sale queue. The bot will automatically announce who's next.",
        inline=False
    )
    embed.add_field(
        name=f"**/leavemoto**",
        value="Removes yourself from the Motorcycle Club sale queue.",
        inline=False
    )
    embed.add_field(
        name=f"**/done**",
        value="Marks your Motorcycle Club sale as complete and moves to the next person in the queue (only usable by the current seller).",
        inline=False
    )
    embed.add_field(
        name=f"**/motostatus**",
        value="Shows who is currently selling and everyone in the Motorcycle Club sale queue.",
        inline=False
    )
    embed.add_field(
        name=f"**/clearmoto**",
        value="**[Admin/Mod Only]** Clears all users from the Motorcycle Club sale queue.",
        inline=False
    )
    embed.add_field(
        name=f"**/removemoto <@user>**",
        value="**[Admin/Mod Only]** Removes a specific user from the Motorcycle Club sale queue or selling spot.",
        inline=False
    )
    embed.add_field(
        name=f"**/ping**",
        value="Checks the bot's latency (response time).",
        inline=False
    )
    embed.add_field(
        name=f"**/clearheists**",
        value="**[Admin/Mod Only]** Clears all active heist lobbies. Use with caution!",
        inline=False
    )
    embed.add_field(
        name=f"**/help**",
        value="Displays this list of available commands.",
        inline=False
    )
    await interaction.response.send_message(embed=embed)

# --- BOT TOKEN ---
# This is a placeholder. Store your actual token securely using environment variables 
# (e.g., using python-dotenv library) or a secure configuration file in your local environment.
bot.run('YOUR_BOT_TOKEN_HERE')