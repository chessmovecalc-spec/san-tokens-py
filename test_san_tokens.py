import unittest

from san_tokens import SanError, explain, is_valid, split_movetext, tokenize


class TokenizeTests(unittest.TestCase):
    def test_pawn_push(self):
        t = tokenize("e4")
        self.assertEqual((t.piece, t.to, t.capture), ("", "e4", False))

    def test_piece_capture_check(self):
        t = tokenize("Nxe5+")
        self.assertEqual((t.piece, t.to, t.capture, t.check), ("N", "e5", True, True))

    def test_disambiguation(self):
        self.assertEqual(tokenize("Rad1").from_file, "a")
        self.assertEqual(tokenize("N1f3").from_rank, "1")
        t = tokenize("Qh4xe1")
        self.assertEqual((t.from_file, t.from_rank, t.to), ("h", "4", "e1"))

    def test_castling(self):
        self.assertEqual(tokenize("O-O").castle, "O-O")
        self.assertEqual(tokenize("O-O-O+").castle, "O-O-O")
        self.assertIn("zeros", tokenize("0-0").notes[0])

    def test_promotion(self):
        t = tokenize("exd8=Q#")
        self.assertEqual((t.promotion, t.mate, t.capture), ("Q", True, True))
        self.assertEqual(tokenize("e8N").promotion, "N")

    def test_annotations(self):
        self.assertEqual(tokenize("Bb5!?").annotation, "!?")
        self.assertEqual(tokenize("Qxf7??").annotation, "??")

    def test_en_passant(self):
        self.assertIn("en passant capture", tokenize("exd6 e.p.").notes)


class InvalidTests(unittest.TestCase):
    def assertBad(self, san, fragment):
        with self.assertRaises(SanError) as cm:
            tokenize(san)
        self.assertIn(fragment, str(cm.exception))

    def test_lowercase_piece(self):
        self.assertBad("nf3", "upper case")

    def test_pawn_letter(self):
        self.assertBad("Pe4", "no letter for pawns")

    def test_long_algebraic(self):
        self.assertBad("e2-e4", "long algebraic")

    def test_off_board(self):
        self.assertBad("Ni9", "a-h and 1-8")

    def test_missing_promotion(self):
        self.assertBad("e8", "must promote")

    def test_bad_promotion_rank(self):
        self.assertBad("e5=Q", "rank 1 or 8")

    def test_pawn_capture_two_files(self):
        self.assertBad("axc3", "adjacent file")

    def test_is_valid(self):
        self.assertTrue(is_valid("Kxh8"))
        self.assertFalse(is_valid(""))


class ExplainAndPgnTests(unittest.TestCase):
    def test_explain(self):
        self.assertEqual(explain("Nbd7"), "knight from the b-file moves to d7")
        self.assertEqual(explain("O-O-O", "black"), "Black castles queenside")
        self.assertEqual(explain("exd8=Q#"), "pawn from the e-file captures on d8 and promotes to a queen, checkmate")

    def test_split_movetext(self):
        pgn = "1.e4 e5 2.Nf3 {main line} Nc6 (2...d6 3.d4) 3.Bb5 a6 $1 1-0"
        self.assertEqual(split_movetext(pgn), ["e4", "e5", "Nf3", "Nc6", "Bb5", "a6"])

    def test_against_python_chess(self):
        """Every SAN produced by python-chess for a real game must tokenize (skipped if not installed)."""
        try:
            import chess
        except ImportError:
            self.skipTest("python-chess not installed")
        board = chess.Board()
        ucis = "e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5c6 d7c6 e1g1 f7f6 d2d4 e5d4 f3d4 c6c5 d4b3 d8d1 f1d1".split()
        for u in ucis:
            mv = chess.Move.from_uci(u)
            self.assertTrue(is_valid(board.san(mv)), board.san(mv))
            board.push(mv)


if __name__ == "__main__":
    unittest.main()
