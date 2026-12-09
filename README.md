# san-tokens-py

Tokenize, validate and explain chess moves written in **Standard Algebraic Notation (SAN)**, in one dependency-free Python file.

SAN is the notation used in PGN files and on every chess site: `e4`, `Nxe5+`, `Rad1`, `O-O-O`, `exd8=Q#`. It looks simple, but a parser has to handle piece letters, disambiguation by file, rank or both, captures, promotion, check and mate suffixes, and annotation glyphs like `!?`. This module splits a move into those parts and gives a readable reason when a string is not valid SAN.

It checks **syntax only**: it does not know the position, so `Nf3` is accepted even if no knight can reach f3. Use it in front of a move generator (for example python-chess) to give users clear error messages before you try a legal-move lookup.

## Install

Copy `san_tokens.py` into your project. Python 3.8+ and the standard library only.

## Usage

```python
from san_tokens import tokenize, explain, is_valid, split_movetext

t = tokenize("exd8=Q#")
print(t.piece or "pawn", t.from_file, t.capture, t.to, t.promotion, t.mate)
# pawn e True d8 Q True

print(explain("Rad1"))            # rook from the a-file moves to d1
print(explain("O-O-O", "black"))  # Black castles queenside
print(is_valid("e2-e4"))          # False

print(split_movetext("1.e4 e5 2.Nf3 {main line} Nc6 (2...d6) 3.Bb5 a6 1-0"))
# ['e4', 'e5', 'Nf3', 'Nc6', 'Bb5', 'a6']
```

### Command line

```
$ python san_tokens.py Nxe5+ Rad1 N1f3 Qh4xe1 O-O-O 'exd8=Q#' 'exd6 e.p.' 'Bb5!?' nf3 e2-e4 e8 Pe4
Nxe5+      OK   knight captures on e5, check
Rad1       OK   rook from the a-file moves to d1
N1f3       OK   knight from rank 1 moves to f3
Qh4xe1     OK   queen on h4 captures on e1
O-O-O      OK   castles queenside
exd8=Q#    OK   pawn from the e-file captures on d8 and promotes to a queen, checkmate
exd6 e.p.  OK   pawn from the e-file captures on d6 en passant
Bb5!?      OK   bishop moves to b5 (interesting move)
nf3        BAD  nf3: piece letters are upper case (K Q R B N); lower case is for files
e2-e4      BAD  e2-e4: looks like long algebraic notation (e2-e4); SAN gives only the destination
e8         BAD  e8: a pawn reaching rank 8 must promote (e.g. e8=Q)
Pe4        BAD  Pe4: SAN has no letter for pawns; write the square only (e.g. e4)
```

PGN movetext (move numbers, `{comments}`, `(variations)`, `$n` NAGs and the result are dropped):

```
$ python san_tokens.py --pgn '1.e4 e5 2.Nf3 Nc6 3.Bb5 a6 {Morphy Defence} 4.Ba4 Nf6 5.O-O Be7 *'
e4         OK   White pawn moves to e4
e5         OK   Black pawn moves to e5
Nf3        OK   White knight moves to f3
Nc6        OK   Black knight moves to c6
Bb5        OK   White bishop moves to b5
a6         OK   Black pawn moves to a6
Ba4        OK   White bishop moves to a4
Nf6        OK   Black knight moves to f6
O-O        OK   White castles kingside
Be7        OK   Black bishop moves to e7
```

The exit code is 1 if any move was invalid, so it works in shell scripts and CI checks on PGN files.

## What is checked

| Part | Example | Rule enforced |
|---|---|---|
| Piece letter | `N`, `Q` | Upper case K Q R B N; pawns have no letter |
| Disambiguation | `Rad1`, `N1f3`, `Qh4xe1` | Optional file, rank or both before the capture mark |
| Capture | `Bxf7`, `exd5` | Pawn captures must come from an adjacent file |
| Promotion | `e8=Q`, `exd1=N` | Only on rank 1 or 8, and required there |
| En passant | `exd6 e.p.` | Only a pawn capture landing on rank 3 or 6 |
| Castling | `O-O`, `O-O-O` | `0-0` accepted with a note |
| Suffix | `+`, `#` | One of them at most |
| Glyph | `!`, `?`, `!!`, `??`, `!?`, `?!` | Mapped to plain-English names |

If you are new to the notation itself (why the knight is `N`, how disambiguation is decided, how castling and promotion are written), the [ChessMoveCalc notation guide](https://chessmovecalc.com/blog/chess-notation-explained/) walks through it with diagrams. I built ChessMoveCalc, and this tokenizer is the kind of check that sits behind a notation explainer.

## Tests

```
$ python -m unittest -v
...
Ran 18 tests in 0.013s

OK
```

One test replays a Ruy Lopez Exchange game with python-chess (if installed) and checks that every SAN string python-chess produces is accepted.

## License

MIT
