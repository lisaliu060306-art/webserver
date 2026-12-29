<div align="center">

![Chess Game: two players, one board, any browser](docs/banner.png)

![Python 3](https://img.shields.io/badge/Python-3-6da36f?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-web_server-24482f?style=for-the-badge&logo=flask&logoColor=white)
![Players](https://img.shields.io/badge/Players-2-ffd95a?style=for-the-badge)

**Play chess with a friend, on one screen or two.**<br>
Made from scratch in Python, with every legal move worked out for you.

[Start playing](#-start-playing) · [Two devices](#-two-devices) · [Features](#-features) · [Help](#-help)

</div>

<table>
  <tr>
    <td width="50%"><img src="docs/menu.png" alt="Main menu with buttons for one device, two devices and how to play"></td>
    <td width="50%"><img src="docs/game.png" alt="Chess board with a knight selected and its legal moves marked"></td>
  </tr>
  <tr>
    <td align="center"><b>Choose how to play</b></td>
    <td align="center"><b>See every legal move</b></td>
  </tr>
</table>

## ♟ Start playing

You need [Python 3](https://www.python.org/downloads/) and Git. **Get the game once:**

```bash
git clone -b two-device-play https://github.com/lisaliu060306-art/webserver.git
```

**Then start it whenever you want to play:**

| On a Mac | On any computer |
| --- | --- |
| Double-click **`start.command`** in the `webserver` folder. The first time takes a little longer. | In the `webserver` folder, run `python3 -m pip install -r requirements.txt` once, then `python3 server.py` |

The game opens in your browser at **http://localhost:8000**. Press <kbd>Ctrl</kbd> + <kbd>C</kbd> in the terminal to stop it.

> [!TIP]
> You can also double-click **`index.html`**. Its buttons take you to the game while the server is running.

## ♜ Two devices

One computer hosts the game. The other player only needs a browser.

```mermaid
flowchart LR
    A["♔ Your computer<br/>runs the game"] <-->|same Wi-Fi| B["♚ Their phone or computer<br/>opens your link"]
```

1. On the host computer, choose **Play on two devices** and pick a color.
2. Send the invite link to the other player.
3. They open it and get the other color. Each move shows up on both screens within about 2 seconds.

Each player can only move their own pieces, and anyone else who opens the link can watch.

## ♛ Features

| | |
| --- | --- |
| 🎯 **Move hints** | Dots for moves, rings for captures |
| 🏰 **Full special moves** | Castling, en passant and pawn promotion |
| 👑 **Knows when it's over** | Check, checkmate, stalemate, and a draw when too few pieces are left |
| 🔄 **Your side of the board** | On two devices, black sees the board from black's side |
| 📱 **Phone friendly** | The board fits small screens |
| ⚔️ **Captured pieces** | Shown above and below the board, with the last move highlighted |

## ♞ Help

<details>
<summary><b>The invite link does not open</b></summary>

- Check that both devices are on the same Wi-Fi.
- If your computer asks about incoming connections, choose **Allow**.
- School and public Wi-Fi often block devices from reaching each other. Try a phone hotspot.

</details>

<details>
<summary><b>My Mac will not open start.command</b></summary>

This can happen if you downloaded a ZIP instead of using `git clone`. Open Terminal in the game folder and run `bash start.command`.

</details>

<details>
<summary><b>"This game no longer exists"</b></summary>

Games end when the server stops. Start a new one from the main menu.

</details>

<details>
<summary><b>"Address already in use"</b></summary>

Another copy of the game is already running. Stop it first.

</details>

## ♝ What's inside

```
index.html            Main menu
templates/chess.html  Game board
server.py             Web server: games, players and moves
chess.py              Chess rules
start.command         Double-click to start on a Mac
test_chess.py         Tests (python3 -m unittest)
add.html              Old practice page, not used by the game
```

## ♙ Ideas for later

- [ ] A computer opponent
- [ ] Playing over the internet
- [ ] Draws by threefold repetition and the 50-move rule

<div align="center">
<br>
<b>♔ Your move. ♚</b>
</div>
