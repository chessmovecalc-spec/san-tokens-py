"""san_tokens: tokenize and validate chess moves written in Standard Algebraic Notation (SAN).

Pure Python standard library. The module checks the *syntax* of a SAN move
(piece letter, disambiguation, capture mark, destination square, promotion,
check/mate suffix and annotation glyph). It does not know the position, so it
cannot tell whether a move is legal; pair it with a move generator for that.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from typing import List, Optional

__all__ = ["SanToken", "SanError", "tokenize", "is_valid", "explain", "split_movetext"]

PIECE_NAMES = {"K": "king", "Q": "queen", "R": "rook", "B": "bishop", "N": "knight", "": "pawn"}
ANNOTATIONS = {
    "!": "good move",
    "?": "mistake",
    "!!": "brilliant move",
    "??": "blunder",
    "!?": "interesting move",
    "?!": "dubious move",
}

# Order matters: castling first, then piece moves, then pawn moves.
_CASTLE = re.compile(r"^(?P<castle>O-O-O|O-O|0-0-0|0-0)(?P<check>[+#])?(?P<nag>!!|\?\?|!\?|\?!|!|\?)?$")
_PIECE = re.compile(
    r"^(?P<piece>[KQRBN])(?P<from_file>[a-h])?(?P<from_rank>[1-8])?(?P<capture>x)?"
    r"(?P<to>[a-h][1-8])(?P<check>[+#])?(?P<nag>!!|\?\?|!\?|\?!|!|\?)?$"
)
_PAWN = re.compile(
    r"^(?:(?P<from_file>[a-h])(?P<capture>x))?(?P<to>[a-h][1-8])"
    r"(?:=?(?P<promo>[QRBN]))?(?P<ep>\s?e\.p\.)?(?P<check>[+#])?(?P<nag>!!|\?\?|!\?|\?!|!|\?)?$"
)


class SanError(ValueError):
    """Raised when a string is not a syntactically valid SAN move."""


@dataclass
class SanToken:
    raw: str
    piece: str = ""  # "" means pawn
    from_file: Optional[str] = None
    from_rank: Optional[str] = None
    capture: bool = False
    to: Optional[str] = None
    promotion: Optional[str] = None
    castle: Optional[str] = None  # "O-O" or "O-O-O"
    check: bool = False
    mate: bool = False
    annotation: Optional[str] = None
    notes: List[str] = field(default_factory=list)


def tokenize(san: str) -> SanToken:
    """Split one SAN move into its parts, or raise SanError with a reason."""
    s = san.strip()
    if not s:
        raise SanError("empty move")

    m = _CASTLE.match(s)
    if m:
        castle = m["castle"].replace("0", "O")
        tok = SanToken(raw=s, piece="K", castle=castle)
        if "0" in m["castle"]:
            tok.notes.append("zeros used instead of the letter O (accepted, but PGN uses O-O)")
        _suffix(tok, m)
        return tok

    m = _PIECE.match(s)
    if m:
        tok = SanToken(raw=s, piece=m["piece"], from_file=m["from_file"], from_rank=m["from_rank"],
                       capture=bool(m["capture"]), to=m["to"])
        _suffix(tok, m)
        return tok

    m = _PAWN.match(s)
    if m:
        tok = SanToken(raw=s, from_file=m["from_file"], capture=bool(m["capture"]), to=m["to"],
                       promotion=m["promo"])
        rank = tok.to[1]
        if tok.capture and abs(ord(tok.from_file) - ord(tok.to[0])) != 1:
            raise SanError(f"{s}: a pawn captures on an adjacent file only")
        if rank in "18" and not tok.promotion:
            raise SanError(f"{s}: a pawn reaching rank {rank} must promote (e.g. {tok.to}=Q)")
        if tok.promotion and rank not in "18":
            raise SanError(f"{s}: promotion is only possible on rank 1 or 8")
        if m["ep"]:
            if not tok.capture or rank not in "36":
                raise SanError(f"{s}: e.p. only applies to a pawn capture landing on rank 3 or 6")
            tok.notes.append("en passant capture")
        if tok.promotion and "=" not in s:
            tok.notes.append("promotion written without '=' (accepted; PGN uses e8=Q)")
        _suffix(tok, m)
        return tok

    raise SanError(_diagnose(s))


def _suffix(tok: SanToken, m: "re.Match[str]") -> None:
    tok.check = m["check"] == "+"
    tok.mate = m["check"] == "#"
    tok.annotation = m["nag"]


def _diagnose(s: str) -> str:
    if s[0] in "kqrbn":
        return f"{s}: piece letters are upper case (K Q R B N); lower case is for files"
    if s[0] == "P":
        return f"{s}: SAN has no letter for pawns; write the square only (e.g. e4)"
    if re.search(r"[i-z9]", s.split("=")[0].lower().replace("x", "")):
        return f"{s}: squares run a-h and 1-8"
    if "-" in s and not s.startswith(("O", "0")):
        return f"{s}: looks like long algebraic notation (e2-e4); SAN gives only the destination"
    return f"{s}: not a valid SAN move"


def is_valid(san: str) -> bool:
    try:
        tokenize(san)
        return True
    except SanError:
        return False


def explain(san: str, color: Optional[str] = None) -> str:
    """Plain-English description of a SAN move (syntax only)."""
    t = tokenize(san)
    who = f"{color.capitalize()} " if color else ""
    if t.castle:
        side = "kingside" if t.castle == "O-O" else "queenside"
        text = f"{who}castles {side}"
    else:
        name = PIECE_NAMES[t.piece]
        origin = ""
        if t.from_file or t.from_rank:
            if t.from_file and t.from_rank:
                origin = f" on {t.from_file}{t.from_rank}"
            elif t.from_file:
                origin = f" from the {t.from_file}-file"
            else:
                origin = f" from rank {t.from_rank}"
        verb = "captures on" if t.capture else "moves to"
        text = f"{who}{name}{origin} {verb} {t.to}"
        if "en passant capture" in t.notes:
            text += " en passant"
        if t.promotion:
            text += f" and promotes to a {PIECE_NAMES[t.promotion]}"
    if t.mate:
        text += ", checkmate"
    elif t.check:
        text += ", check"
    if t.annotation:
        text += f" ({ANNOTATIONS[t.annotation]})"
    return text


_MOVE_NUMBER = re.compile(r"^\d+\.(\.\.)?$|^\d+\.\.\.$")
_RESULTS = {"1-0", "0-1", "1/2-1/2", "*"}


def split_movetext(movetext: str) -> List[str]:
    """Pull SAN moves out of PGN movetext: drops move numbers, comments {...}, variations (...), NAGs $n and results."""
    text = re.sub(r"\{[^}]*\}", " ", movetext)
    while re.search(r"\([^()]*\)", text):
        text = re.sub(r"\([^()]*\)", " ", text)
    text = re.sub(r"(\d+)\.(\.\.)?", r"\1. ", text)  # "1.e4" -> "1. e4"
    moves = []
    for word in text.split():
        if _MOVE_NUMBER.match(word) or word in _RESULTS or word.startswith("$"):
            continue
        moves.append(word)
    return moves


def main(argv: List[str]) -> int:
    if not argv:
        print("usage: python san_tokens.py MOVE [MOVE ...]   or   python san_tokens.py --pgn 'movetext'")
        return 2
    moves = split_movetext(argv[1]) if argv[0] == "--pgn" else argv
    status = 0
    for i, mv in enumerate(moves):
        color = None
        if argv[0] == "--pgn":
            color = "white" if i % 2 == 0 else "black"
        try:
            print(f"{mv:<10} OK   {explain(mv, color)}")
        except SanError as e:
            print(f"{mv:<10} BAD  {e}")
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
