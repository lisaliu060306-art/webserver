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
        self.client.post("/new")

    def move(self, frm, to, **extra):
        return self.client.post("/move", json={"from": frm, "to": to, **extra}).json

    def test_page_loads(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_rejects_bad_moves(self):
        self.assertIn("error", self.move("B1", "D2"))  # own pawn is there
        self.assertIn("error", self.move("E7", "E5"))  # black cannot start
        self.assertIn("error", self.move("E2", "E4", promotion="King"))
        self.assertEqual(self.client.post("/move", data="x").status_code, 400)

    def test_fools_mate_and_new_game(self):
        for frm, to in [("F2", "F3"), ("E7", "E5"), ("G2", "G4"), ("D8", "H4")]:
            self.assertEqual(self.move(frm, to), {"success": True})
        self.assertEqual(self.client.get("/state").json["status"], "checkmate")
        self.assertEqual(self.move("A2", "A3"), {"error": "The game is over"})
        self.client.post("/new")
        state = self.client.get("/state").json
        self.assertEqual((state["turn"], state["status"], len(state["pieces"])), ("white", "playing", 32))


if __name__ == "__main__":
    unittest.main()
