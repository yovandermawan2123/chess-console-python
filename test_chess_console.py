# ----------------------
# Unit tests
# ----------------------
import unittest
from chess_console import *

class TestChess(unittest.TestCase):
    def test_initial_setup(self):
        b = Board()
        # check rooks
        self.assertIsInstance(b.get_piece((0,0)), Rook)
        self.assertIsInstance(b.get_piece((7,7)), Rook)
        # check pawns
        self.assertIsInstance(b.get_piece((1,3)), Pawn)
        self.assertIsInstance(b.get_piece((6,3)), Pawn)
        # kings
        self.assertIsInstance(b.get_piece((0,4)), King)
        self.assertIsInstance(b.get_piece((7,4)), King)

    def test_pawn_moves(self):
        b = Board()
        # white pawn at (6,0) can move to (5,0)
        self.assertTrue(b.get_piece((6,0)).can_move((6,0),(5,0),b))
        # blocked two-step (if we put a piece in between)
        b.set_piece((5,0), Pawn(WHITE))
        with self.assertRaises(ValueError):
            b.move_piece((6,0),(4,0),WHITE)

    def test_knight_move(self):
        b = Board()
        # black knight at (0,1) can move to (2,2)
        self.assertTrue(b.get_piece((0,1)).can_move((0,1),(2,2),b))
        # moving a knight owned by black on white's turn should error
        with self.assertRaises(ValueError):
            b.move_piece((0,1),(2,2),WHITE)

    def test_illegal_move_same_color_capture(self):
        b = Board()
        # attempt to capture own piece
        with self.assertRaises(ValueError):
            b.move_piece((7,0),(7,1),WHITE)

    def test_king_capture_ends_game(self):
        b = Board()
        # clear board, put white king and black rook
        b.grid = [[None]*8 for _ in range(8)]
        b.set_piece((7,4), King(WHITE))
        b.set_piece((0,4), King(BLACK))
        b.set_piece((6,4), Rook(BLACK))
        # black rook moves to capture white king
        captured = b.move_piece((6,4),(7,4),BLACK)
        self.assertTrue(captured)

if __name__ == '__main__':
    import unittest

    class NumberedResult(unittest.TextTestResult):
        counter = 0

        def _get_test_name(self, test):
            # Ambil nama function test → test_initial_setup
            return test._testMethodName

        def addSuccess(self, test):
            NumberedResult.counter += 1
            name = self._get_test_name(test)
            print(f"Test {NumberedResult.counter} ({name}): OK")
            super().addSuccess(test)

        def addFailure(self, test, err):
            NumberedResult.counter += 1
            name = self._get_test_name(test)
            print(f"Test {NumberedResult.counter} ({name}): FAIL")
            super().addFailure(test, err)

        def addError(self, test, err):
            NumberedResult.counter += 1
            name = self._get_test_name(test)
            print(f"Test {NumberedResult.counter} ({name}): ERROR")
            super().addError(test, err)

    class NumberedRunner(unittest.TextTestRunner):
        resultclass = NumberedResult

    unittest.main(testRunner=NumberedRunner(), verbosity=0)

