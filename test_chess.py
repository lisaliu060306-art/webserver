import unittest

import server
from chess import *


def from_fen(fen):
    """Builds a board from FEN, the standard text format for chess positions"""
    rows, turn, castling, en_passant = fen.split()[:4]
    letters = {"p": Pawn, "r": Rook, "n": Knight, "b": Bishop, "q": Queen, "k": King}
    b = Board(fill_pieces=False)
    for i, row in enumerate(rows.split("/")):
        col = 0
        for ch in row:
            if ch.isdigit():
                col += int(ch)
                continue
            color = Color.W if ch.isupper() else Color.B
            piece = letters[ch.lower()](color, f"{'ABCDEFGH'[col]}{8 - i}")
            if isinstance(piece, Rook):
                right = {"H1": "K", "A1": "Q", "H8": "k", "A8": "q"}.get(piece.square)
                piece.has_moved = right not in list(castling)
            b.pieces.append(piece)
            col += 1
    b.en_passant = None if en_passant == "-" else en_passant.upper()
    return b, Color.W if turn == "w" else Color.B


def count_games(b, color, depth):
    """Counts every possible sequence of moves. The right totals are published."""
    if depth == 0:
        return 1
    total = 0
    for p in list(b.pieces):
        if p.color != color:
            continue
        for sq in b.legal_moves(p):
            promotes = isinstance(p, Pawn) and sq[1] in "18"
            for promotion in (PROMOTIONS if promotes else ["Queen"]):
                saved = [(x, x.square, x.has_moved) for x in b.pieces], b.en_passant
                b.move_piece(p, sq, promotion)
                total += count_games(b, other_color(color), depth - 1)
                b.pieces = [x for x, _, _ in saved[0]]
                for x, square, moved in saved[0]:
                    x.square, x.has_moved = square, moved
                b.en_passant = saved[1]
    return total


class RulesTest(unittest.TestCase):
    def test_move_counts(self):
        # Standard positions covering castling, en passant, pins and promotion
        for fen, expected in [
            ("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -", [20, 400, 8902]),
            ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -", [48, 2039]),
            ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - -", [14, 191, 2812]),
            ("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq -", [6, 264]),
            ("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ -", [44, 1486]),
        ]:
            for depth, count in enumerate(expected, 1):
                with self.subTest(fen=fen, depth=depth):
                    self.assertEqual(count_games(*from_fen(fen), depth), count)

    def test_game_status(self):
        for fen, status in [
            ("k7/8/1Q6/8/8/8/8/7K b - -", "stalemate"),
            ("R5k1/5ppp/8/8/8/8/8/7K b - -", "checkmate"),
            ("R5k1/5pp1/8/8/8/8/8/7K b - -", "check"),
            ("k7/8/8/8/8/8/8/6NK b - -", "draw"),
        ]:
            with self.subTest(fen=fen):
                b, color = from_fen(fen)
                self.assertEqual(b.game_status(color), status)


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.client = server.app.test_client()

    def create(self, mode, color="white"):
        data = self.client.post("/games", json={"mode": mode, "color": color}).json
        self.url = f"/games/{data['id']}"
        return data["key"]

    def join(self):
        return self.client.post(f"{self.url}/join").json["key"]

    def state(self, key=None):
        return self.client.get(f"{self.url}/state", headers={"X-Player-Key": key or ""}).json

    def move(self, key, frm, to, **extra):
        return self.client.post(f"{self.url}/move", json={"from": frm, "to": to, **extra},
                                headers={"X-Player-Key": key or ""}).json

    def restart(self, key):
        return self.client.post(f"{self.url}/restart", headers={"X-Player-Key": key or ""}).json

    def test_pages_load(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/game/abc").status_code, 200)
        self.assertEqual(self.client.get("/games/abc/state").status_code, 404)

    def test_one_device(self):
        key = self.create("local")
        self.assertIsNone(self.join())  # nobody else can take a color
        self.assertIn("error", self.move(None, "E2", "E4"))
        self.assertIn("error", self.move(key, "B1", "D2"))  # own pawn is there
        self.assertIn("error", self.move(key, "E7", "E5"))  # black cannot start
        self.assertIn("error", self.move(key, "E2", "E4", promotion="King"))
        for frm, to in [("F2", "F3"), ("E7", "E5"), ("G2", "G4"), ("D8", "H4")]:
            self.assertEqual(self.move(key, frm, to), {"success": True})
        self.assertEqual(self.state(key)["status"], "checkmate")
        self.assertEqual(self.move(key, "A2", "A3"), {"error": "The game is over"})
        self.assertEqual(self.restart(key), {"success": True})
        self.assertEqual(self.state(key)["status"], "playing")

    def test_two_devices(self):
        black = self.create("online", "black")
        self.assertTrue(self.state(black)["invite"])
        white = self.join()
        self.assertIsNone(self.join())  # a third person can only watch
        self.assertEqual((self.state(white)["you"], self.state(black)["you"], self.state()["you"]),
                         (["white"], ["black"], []))
        self.assertIn("error", self.move(black, "E2", "E4"))
        self.assertIn("error", self.move(None, "E2", "E4"))
        self.assertEqual(self.move(white, "E2", "E4"), {"success": True})
        self.assertIn("error", self.move(white, "E7", "E5"))
        self.assertEqual(self.move(black, "E7", "E5"), {"success": True})
        self.assertIn("error", self.restart(white))  # not in the middle of a game

    def test_waits_for_second_player(self):
        white = self.create("online")
        self.assertIn("error", self.move(white, "E2", "E4"))

    def test_games_are_separate(self):
        key = self.create("local")
        self.move(key, "E2", "E4")
        self.assertEqual(self.state(self.create("local"))["turn"], "white")


if __name__ == "__main__":
    unittest.main()
