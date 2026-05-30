# Heist Bot 🎮

A feature-rich Discord utility bot designed to manage GTA V Heist Crew lobbies and Motorcycle Club (MC) sale queues. It streamlines player coordination with automated lobby closures, dynamic queue tracking, and visual feedback via embedded GIFs.

## 🚀 Features
* **Heist Lobby Management:** Users can create dedicated lobbies for specific heists (e.g., Cayo Perico, Diamond Casino) with enforced minimum and maximum player counts.
* **Auto-Timeout:** Active lobbies automatically close after 15 minutes to keep channels clean.
* **MC Sale Queue:** A structured queue system (`/joinmoto`, `/done`) that tracks who is currently selling and who is next in line.
* **Admin Controls:** Server moderators can forcefully clear queues or remove specific users to maintain order.
  
## 📖 How It Works in Practice

Running a GTA Online crew can get chaotic, especially when trying to coordinate players for a heist or figuring out whose MC businesses to sell next. This bot solves those two specific problems:

* **No More "Who wants to do a heist?" Spam**
  * A player simply types `/startheist Cayo Perico` to open a visual lobby.
  * Other players click the ✅ reaction on the message to join.
  * Once the required minimum player count is reached (e.g., 2 players for Cayo), the bot announces the lobby is ready.
  * After 15 minutes, it automatically closes the lobby to keep your Discord channels free from old, abandoned heist requests.

* **A Fair, Automated Sale Queue**
  * When multiple people need to sell their Motorcycle Club (MC) businesses, players type `/joinmoto` to enter a virtual line.
  * The bot actively tracks and displays exactly who is currently selling.
  * When the current seller finishes, they type `/done`.
  * The bot automatically pings the next person in line, keeping the grind smooth, fair, and organized.

## 🛠️ Tech Stack
* **Language:** Python 3.x
* **Library:** `discord.py` (via `discord.ext.commands` and `app_commands`)
* **Concurrency:** `asyncio` for non-blocking task management.

## 📁 File Structure
* `main.py` — The core bot script containing all command logic, event listeners, and state dictionaries.
* `.gitignore` — Ensures local virtual environments (`venv/`) and cache files are not tracked by Git.

## 💻 How to Run Locally

1. Clone this repository to your local machine:
```
git clone https://github.com/mythical-invader/gta-utility-discord-bot.git
```
2. Navigate to the project directory and create a virtual environment:

      Bash:
      `python -m venv venv`

3. Activate the virtual environment:

    * Windows: venv\Scripts\activate

    * Mac/Linux: source venv/bin/activate

4. Install the required Discord library:

      Bash:
      `pip install discord.py`

5. Open main.py and replace the placeholder URLs (YOUR_MAIN_GIF_URL_HERE, etc.) with your actual image links.

6. Add your actual Discord Bot Token securely at the very bottom of the main.py script.

7. Run the bot:

      Bash:
      `python main.py`
   
---

## 📜 Available Commands

`/startheist <heist>` - Starts a new gathering lobby.

`/showlobbies` - Displays all active lobbies.

`/joinmoto` - Enters the MC sale queue.

`/motostatus` - Shows the current queue order.

`/done` - Passes the selling turn to the next player.

`/leavemoto` - Removes yourself from the sale queue.

`/ping` - Checks the bot's latency.

`/clearheists` - [Admin] Clears all active heist lobbies.

`/clearmoto` - [Admin] Clears all users from the sale queue.

`/removemoto <user>` - [Admin] Removes a specific user from the queue.

`/help` - Displays the full list of available commands.
