"""
Console-based Chess game.

Run the game:
    python chess_console.py

Run unit tests:
    python test_chess_console.py

"""

from copy import deepcopy
import re
import sys

WHITE = 'white'
BLACK = 'black'

FILES = 'abcdefgh'
RANKS = '12345678'

class Piece:
    def __init__(self, color):
        self.color = color

    def symbol(self):
        raise NotImplementedError

    def can_move(self, start, end, board): 
        """Return True if piece-specific movement rules allow the move (ignoring checks).
        start,end are (r,c)
        board is Board instance
        """
        raise NotImplementedError

class King(Piece):
    def symbol(self):
        return 'K' if self.color == WHITE else 'k'

    def can_move(self, start, end, board):
        dr = abs(start[0]-end[0])
        dc = abs(start[1]-end[1])
        return max(dr,dc) == 1

class Queen(Piece):
    def symbol(self):
        return 'Q' if self.color == WHITE else 'q'

    def can_move(self, start, end, board):
        return Rook(self.color).can_move(start,end,board) or Bishop(self.color).can_move(start,end,board)

class Rook(Piece):
    def symbol(self):
        return 'R' if self.color == WHITE else 'r'

    def can_move(self, start, end, board):
        sr,sc = start; er,ec = end
        if sr != er and sc != ec:
            return False
        # path clear
        return board.is_path_clear(start, end)

class Bishop(Piece):
    def symbol(self):
        return 'B' if self.color == WHITE else 'b'

    def can_move(self, start, end, board):
        sr,sc = start; er,ec = end
        if abs(sr-er) != abs(sc-ec):
            return False
        return board.is_path_clear(start, end)

class Knight(Piece):
    def symbol(self):
        return 'N' if self.color == WHITE else 'n'

    def can_move(self, start, end, board):
        dr = abs(start[0]-end[0])
        dc = abs(start[1]-end[1])
        return (dr,dc) in [(1,2),(2,1)]

class Pawn(Piece):
    def symbol(self):
        return 'P' if self.color == WHITE else 'p'

    def can_move(self, start, end, board):
        sr,sc = start; er,ec = end
        direction = -1 if self.color == WHITE else 1  # white moves up (lower row index)
        # simple forward move
        if sc == ec:
            # one square
            if er == sr + direction and board.get_piece(end) is None:
                return True
            # two squares from starting rank
            start_rank = 6 if self.color == WHITE else 1
            if sr == start_rank and er == sr + 2*direction and board.get_piece(end) is None:
                between = (sr + direction, sc)
                if board.get_piece(between) is None:
                    return True
            return False
        else:
            # capture move
            if abs(ec-sc) == 1 and er == sr + direction:
                dest_piece = board.get_piece(end)
                return dest_piece is not None and dest_piece.color != self.color
            return False

PIECE_MAP = {
    'K': King, 'Q': Queen, 'R': Rook, 'B': Bishop, 'N': Knight, 'P': Pawn,
    'k': King, 'q': Queen, 'r': Rook, 'b': Bishop, 'n': Knight, 'p': Pawn,
}

class Board:
    def __init__(self):
        # 8x8 grid, rows 0..7, cols 0..7. Row 0 is top (Black's back rank), row7 is bottom (White's back rank)
        self.grid = [[None for _ in range(8)] for _ in range(8)]
        self.setup_standard()

    def setup_standard(self):
        # black back rank
        back = ['r','n','b','q','k','b','n','r']
        for c,ch in enumerate(back):
            self.grid[0][c] = PIECE_MAP[ch](BLACK)
            self.grid[1][c] = Pawn(BLACK)
            self.grid[6][c] = Pawn(WHITE)
            self.grid[7][c] = PIECE_MAP[back[c].upper()](WHITE)

    def in_bounds(self, pos):
        r,c = pos
        return 0 <= r < 8 and 0 <= c < 8

    def get_piece(self, pos):
        r,c = pos
        if not self.in_bounds(pos):
            return None
        return self.grid[r][c]

    def set_piece(self, pos, piece):
        r,c = pos
        self.grid[r][c] = piece

    def is_path_clear(self, start, end):
        sr,sc = start; er,ec = end
        dr = er - sr
        dc = ec - sc
        step_r = 0 if dr==0 else (1 if dr>0 else -1)
        step_c = 0 if dc==0 else (1 if dc>0 else -1)
        r,c = sr + step_r, sc + step_c
        while (r,c) != (er,ec):
            if self.get_piece((r,c)) is not None:
                return False
            r += step_r; c += step_c
        # destination can be empty or occupied by opponent
        dest = self.get_piece(end)
        src = self.get_piece(start)
        if dest is not None and dest.color == src.color:
            return False
        return True

    def find_king(self, color):
        for r in range(8):
            for c in range(8):
                p = self.grid[r][c]
                if isinstance(p, King) and p.color == color:
                    return (r,c)
        return None

    def is_square_attacked(self, square, attacker_color):
        # check if any piece of attacker_color can move to square (ignoring checks)
        for r in range(8):
            for c in range(8):
                p = self.grid[r][c]
                if p is None or p.color != attacker_color:
                    continue
                if isinstance(p, Pawn):
                    # pawns attack diagonally
                    dir = -1 if p.color == WHITE else 1
                    for dc in (-1,1):
                        ar = r + dir; ac = c + dc
                        if (ar,ac) == square:
                            return True
                    continue
                if p.can_move((r,c), square, self):
                    # need to ensure path clear for sliding pieces; can_move calls is_path_clear
                    # but that method already checks dest color
                    return True
        return False

    def move_piece(self, start, end, player_color):
        """Attempt to move piece; raise ValueError on invalid move. Return True if move captures king.
        """
        if not (self.in_bounds(start) and self.in_bounds(end)):
            raise ValueError('Position out of bounds')
        piece = self.get_piece(start)
        if piece is None:
            raise ValueError('No piece at start')
        if piece.color != player_color:
            raise ValueError('Not your piece')
        dest = self.get_piece(end)
        if dest is not None and dest.color == player_color:
            raise ValueError('Cannot capture your own piece')
        # piece-specific movement rules
        if not piece.can_move(start,end,self):
            raise ValueError('Illegal piece move')
        # simulate move and check king safety
        snapshot = deepcopy(self.grid)
        self.set_piece(end, piece)
        self.set_piece(start, None)
        # pawn promotion
        if isinstance(piece, Pawn):
            if (piece.color == WHITE and end[0] == 0) or (piece.color == BLACK and end[0] == 7):
                # promote to queen
                self.set_piece(end, Queen(piece.color))
        # find own king
        king_pos = self.find_king(player_color)
        if king_pos is None:
            # king captured as a result (shouldn't happen when moving own piece), but handle
            self.grid = snapshot
            return True
        # if king is in check after move, illegal
        opponent = BLACK if player_color == WHITE else WHITE
        if self.is_square_attacked(king_pos, opponent):
            self.grid = snapshot
            raise ValueError('Move would leave king in check')
        # capture king detection
        captured_king = isinstance(dest, King)
        return captured_king

    def print_board(self):
        # prints with ranks 8..1 and files a..h
        print('   ' + ' '.join(FILES))
        for r in range(8):
            row_label = 8 - r
            row_pieces = []
            for c in range(8):
                p = self.grid[r][c]
                row_pieces.append(p.symbol() if p else '.')
            print(f"{row_label}  " + ' '.join(row_pieces))
        print('')

    @staticmethod
    def algebraic_to_index(s):
        # e.g., b2 -> (6,1) because b2 is row 6 (index) and col 1
        s = s.strip()
        if len(s) != 2:
            raise ValueError('Invalid algebraic')
        file = s[0]
        rank = s[1]
        if file not in FILES or rank not in RANKS:
            raise ValueError('Invalid algebraic')
        c = FILES.index(file)
        r = 8 - int(rank)
        return (r,c)

    @staticmethod
    def parse_input(text):
        # accept formats: "1,3 2,3" or "b2 b3" or "b2,b3" or "b2,b3" with comma separation
        text = text.strip()
        # replace commas between coords with space
        text = text.replace(',', ' ')
        parts = text.split()
        if len(parts) != 2:
            raise ValueError('Input must contain start and end')
        def parse_token(t):
            t = t.strip()
            # numeric form r,c where each is 1-8? e.g., "1,3" became "1 3" so token might be "1" - but we expect tokens like "1,3 2,3" -> after replacement becomes '1 3 2 3' -> parts length 4 - so we instead support "1,3 2,3" explicitly through regex
            if re.match(r'^\d,\d$', t) or re.match(r'^\d,\d$', t):
                # not expected due to replacement
                nums = t.split(',')
                r = int(nums[0]) - 1
                c = int(nums[1]) - 1
                return (r,c)
            # algebraic
            if re.match(r'^[a-h][1-8]$', t.lower()):
                return Board.algebraic_to_index(t.lower())
            # numeric comma pair like '1,3' might have been kept if user used no space; try to parse
            if re.match(r'^\d,\d$', t):
                r = int(t.split(',')[0]) - 1; c = int(t.split(',')[1]) - 1
                return (r,c)
            # numeric '1 3' won't get here because split separates; handle '1 3 2 3' earlier
            # try if it's two numbers separated by something
            m = re.match(r'^(\d)\s*(\d)$', t)
            if m:
                r = int(m.group(1))-1; c = int(m.group(2))-1
                return (r,c)
            raise ValueError('Unrecognized token: '+t)
        # Special-case: if original had commas and no spaces like '1,3 2,3' -> after replace becomes '1 3 2 3'
        # To handle that, if parts are 4 numeric tokens we can parse as two pairs
        if len(parts) == 4 and all(p.isdigit() for p in parts):
            sr = int(parts[0])-1; sc = int(parts[1])-1; er = int(parts[2])-1; ec = int(parts[3])-1
            return ( (sr,sc), (er,ec) )
        start = parse_token(parts[0])
        end = parse_token(parts[1])
        return (start, end)


# Simple CLI game

def play():
    board = Board()
    current = WHITE
    while True:
        board.print_board()
        print(f"{current.capitalize()}'s turn. Enter move (e.g. b2 b3 or 2,2 3,2). Type 'quit' to exit.")
        text = input('> ').strip()
        if text.lower() in ('quit','exit'):
            print('Goodbye')
            break
        try:
            start,end = Board.parse_input(text)
        except ValueError as e:
            print('Input error:', e)
            continue
        try:
            captured_king = board.move_piece(start,end,current)
        except ValueError as e:
            print('Move error:', e)
            continue
        if captured_king:
            board.print_board()
            print(f"{current.capitalize()} captured the opponent king. {current.capitalize()} wins!")
            break
        # switch player
        current = BLACK if current == WHITE else WHITE



if __name__ == '__main__':
    # If file executed directly, start interactive game. Unit tests run via `python -m unittest`.
    play()
