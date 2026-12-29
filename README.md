# Chess Game

A two-player chess game that runs in your browser, built with Python and Flask.
Play on one screen, or on two devices connected to the same Wi-Fi.

| Main menu | Game |
| --- | --- |
| ![Main menu with buttons for one device, two devices and how to play](docs/menu.png) | ![Chess board with a knight selected and its legal moves marked](docs/game.png) |

## Start the game

You need Python 3 and Git.

```
git clone -b two-device-play https://github.com/lisaliu060306-art/webserver.git
cd webserver
python3 -m pip install -r requirements.txt
python3 server.py
```

Open http://localhost:8000 and choose how to play. Press Ctrl+C in the terminal to stop.

### One device

Choose **Play on this device** and take turns on the same screen.

### Two devices

1. Choose **Play on two devices** and pick a color.
2. Send the invite link to the other player.
3. They open it in their browser. They don't need to install anything.

Only one person runs the server, and both devices must be on the same Wi-Fi.
Anyone else who opens the link can watch.

## Features

- Shows the legal moves of the piece you click
- Castling, en passant and pawn promotion
- Check, checkmate, stalemate, and a draw when too few pieces are left
- Captured pieces and the last move are shown
- Each player can only move their own color, and black sees the board from their own side

## If something goes wrong

- **The invite link does not open:** check that both devices are on the same Wi-Fi. If your
  computer asks about incoming connections, choose Allow. School and public Wi-Fi often block
  devices from reaching each other, so try a phone hotspot.
- **"This game no longer exists":** games are kept in memory, so stopping the server ends them.
  Start a new one from the main menu.
- **"Address already in use":** another copy of the server is running. Stop it first.

## Files

```
server.py             Web server: games, players and moves
chess.py              Chess rules
templates/home.html   Main menu
templates/chess.html  Game page
test_chess.py         Tests
add.html              Old practice page, not used by the game
```

Run the tests with `python3 -m unittest`.

## Not included yet

- A computer opponent
- Draws by threefold repetition or the 50-move rule
- Playing over the internet
