import secrets
import socket
import time
import webbrowser
from pathlib import Path
from threading import Lock, Timer

from flask import Flask, jsonify, request, render_template, send_file
from chess import Board, Color, PROMOTIONS, find_piece_in_pos, other_color
#x = 2
app = Flask(__name__)

PORT = 8000
GAME_OVER = ("checkmate", "stalemate", "draw")
WHITE, BLACK = Color.W.value, Color.B.value
FORGET_AFTER = 24 * 60 * 60  # delete games nobody has opened for a day

class Game:
    """
    One chess game. Each player's browser holds a secret key.
    "local": one key plays both colors. "online": one key per color.
    """
    def __init__(self, mode, color):
        self.mode = mode
        self.keys = {WHITE: None, BLACK: None}
        self.last_used = time.time()
        self.restart()
        key = secrets.token_urlsafe(16)
        if mode == "local":
            self.keys = {WHITE: key, BLACK: key}
        else:
            self.keys[color] = key
        self.first_key = key

    def restart(self):
        self.board = Board()
        self.turn = WHITE
        self.last_move = []  # squares to highlight

    def status(self):
        return self.board.game_status(Color(self.turn))

    def colors_of(self, key):
        """The colors this key may move. Empty for someone who is only watching"""
        return [c for c, k in self.keys.items() if k and k == key]

    def waiting(self):
        return None in self.keys.values()

games = {}
# Flask answers requests in parallel, so only one may use the games at a time
games_lock = Lock()

def find_game(game_id):
    game = games.get(game_id)
    if game:
        game.last_used = time.time()
    return game

def no_game():
    return jsonify({"error": "This game no longer exists"}), 404

def player_key():
    return request.headers.get("X-Player-Key")

def network_address():
    """This computer's address on the Wi-Fi, or None. Nothing is actually sent"""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 80))
            return s.getsockname()[0]
        except OSError:
            return None

def invite_link(game_id):
    """Link for the other player. "localhost" only works on this computer, so swap it"""
    root = request.host_url
    host, _, port = request.host.partition(":")
    if host in ("localhost", "127.0.0.1"):
        address = network_address()
        if address:
            root = f"http://{address}:{port or 80}/"
    return f"{root}game/{game_id}"

@app.route("/")
def index():
    # index.html sits next to this file so it can also be opened by double-clicking
    return send_file(Path(__file__).with_name("index.html"))

@app.route("/game/<game_id>")
def game_page(game_id):
    return render_template("chess.html", game_id=game_id)

@app.route("/games", methods=["POST"])
def create_game():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get("mode") not in ("local", "online"):
        return jsonify({"error": "Choose how to play"}), 400
    color = data.get("color", WHITE)
    if color not in (WHITE, BLACK):
        return jsonify({"error": "Choose white or black"}), 400
    with games_lock:
        for old_id, old in list(games.items()):
            if time.time() - old.last_used > FORGET_AFTER:
                del games[old_id]
        game_id = secrets.token_urlsafe(6)
        game = games[game_id] = Game(data["mode"], color)
    return jsonify({"id": game_id, "key": game.first_key})

@app.route("/games/<game_id>/join", methods=["POST"])
def join(game_id):
    """Gives the free color to a new player. If both are taken, they can watch"""
    with games_lock:
        game = find_game(game_id)
        if not game:
            return no_game()
        if game.colors_of(player_key()):
            return jsonify({"key": player_key()})
        for color, key in game.keys.items():
            if key is None:
                game.keys[color] = secrets.token_urlsafe(16)
                return jsonify({"key": game.keys[color]})
    return jsonify({"key": None})

@app.route("/games/<game_id>/state")
def state(game_id):
    with games_lock:
        game = find_game(game_id)
        if not game:
            return no_game()
        status = game.status()
        mine = game.colors_of(player_key())
        my_turn = game.turn in mine and not game.waiting() and status not in GAME_OVER
        pieces_list = []
        for p in game.board.pieces:
            can_move = my_turn and p.color.value == game.turn
            pieces_list.append({
                "type": p.__class__.__name__,
                "color": p.color.value,
                "square": p.square,
                "moves": game.board.legal_moves(p) if can_move else []
            })
        return jsonify({
            "pieces": pieces_list, "turn": game.turn, "status": status,
            "mode": game.mode, "you": mine, "waiting": game.waiting(),
            "last_move": game.last_move,
            "invite": invite_link(game_id) if mine and game.waiting() else None
        })

@app.route("/games/<game_id>/move", methods=["POST"])
def move(game_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Send a move as JSON"}), 400
    frm = data.get("from")
    to = data.get("to")
    promotion = data.get("promotion") or "Queen"
    if not isinstance(promotion, str) or promotion not in PROMOTIONS:
        return jsonify({"error": "A pawn cannot become that piece"}), 400

    with games_lock:
        game = find_game(game_id)
        if not game:
            return no_game()
        mine = game.colors_of(player_key())
        if not mine:
            return jsonify({"error": "You are only watching this game"}), 403
        if game.waiting():
            return jsonify({"error": "Wait for the other player to join"})
        if game.status() in GAME_OVER:
            return jsonify({"error": "The game is over"})
        if game.turn not in mine:
            return jsonify({"error": "Not your turn!"})
        piece = find_piece_in_pos(game.board, frm)
        if not piece:
            return jsonify({"error": f"No piece at {frm}"})
        if piece.color.value != game.turn:
            return jsonify({"error": "That is not your piece!"})
        if to not in game.board.legal_moves(piece):
            return jsonify({"error": "Illegal move!"})

        game.board.move_piece(piece, to, promotion)
        game.last_move = [frm, to]
        game.turn = other_color(piece.color).value

    return jsonify({"success": True})

@app.route("/games/<game_id>/restart", methods=["POST"])
def restart(game_id):
    with games_lock:
        game = find_game(game_id)
        if not game:
            return no_game()
        if not game.colors_of(player_key()):
            return jsonify({"error": "You are only watching this game"}), 403
        # One online player should not be able to wipe a game the other is playing
        if game.mode == "online" and game.status() not in GAME_OVER:
            return jsonify({"error": "Finish this game first"})
        game.restart()
    return jsonify({"success": True})

if __name__ == "__main__":
    print(f"\nPlay on this computer:  http://localhost:{PORT}")
    if network_address():
        print(f"Other devices on your Wi-Fi:  http://{network_address()}:{PORT}\n")
    # Open the page once the server has had a moment to start
    Timer(1, webbrowser.open, [f"http://localhost:{PORT}"]).start()
    # 0.0.0.0 lets other devices connect. Keep debug off: it is unsafe to share
    app.run(host="0.0.0.0", port=PORT, debug=False)

# from datetime import date
# from datetime import datetime
# from enum import Enum

# app = Flask(__name__)

# @app.route("/")
# def hello_world():
#     now = datetime.now()
#     return str(now)

# # http://127.0.0.1:5000/abc
# @app.route("/abc")
# def m1():
#     return "hello Lisa!"

# # http://127.0.0.1:5000/m2?q=Lisa
# @app.route("/m2")
# def m2():
#     sss = request.args.get('q', 'Guest')
#     return f"You reqeusted {sss}!"

# # http://127.0.0.1:5000/m3?q=Test&g=Lisa
# @app.route("/m3")
# def m3():
#     qqq = request.args.get('q', 'Hello')
#     ggg = request.args.get('g', 'Guest')
#     return f"{qqq} {ggg}!"

# @app.route("/add")
# def m4():
#     qqq = request.args.get('a', '10')
#     ggg = request.args.get('b', '20')
#     return str((int(qqq)+int(ggg)))

# @app.route("/movepiece")
# def m5():
#     current_pos = request.args.get('a', 'D4')
#     direction = request.args.get('b', 'NE')
#     print(f"move piece at {current_pos} in the {direction} direction")
#     return next_square(current_pos, Direction[direction])

# class Direction(Enum):
#     N = [0, 1, None, "8"]
#     E = [1, 0, "H", None]
#     S = [0, -1, None, "1"]
#     W = [-1, 0, "A", None]
#     NE = [1, 1, "H", "8"]
#     NW = [-1, 1, "A", "8"]
#     SW = [-1, -1, "A", "1"]
#     SE = [1, -1, "H", "1"]

# def next_square(current_square,direction):
#     # print(f"Moving {direction.name} from {current_square}")
#     x = int(current_square[1])
#     z = current_square[0]
#     arr = direction.value
#     x1 = x + arr[1]
#     z1 = (chr(ord(z) + arr[0]))
#     return (f"{z1}{x1}".upper())


# if __name__ == "__main__":
#     app.run(debug=True)

