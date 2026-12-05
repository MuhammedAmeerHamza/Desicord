"""Core rules for Desicord Ludo. Independent of Discord UI."""
from __future__ import annotations
from dataclasses import dataclass, field
import random

COLORS = ("Red", "Green", "Yellow", "Blue")
START_OFFSETS = (0, 13, 26, 39)
SAFE_SQUARES = {0, 8, 13, 21, 26, 34, 39, 47}
FINISH = 57

@dataclass
class Player:
    name: str
    color: str
    user_id: int | None = None
    is_bot: bool = False
    tokens: list[int] = field(default_factory=lambda: [-1, -1, -1, -1])
    consecutive_sixes: int = 0
    finished: bool = False

@dataclass
class LudoGame:
    players: list[Player]
    current: int = 0
    last_roll: int | None = None
    winner: int | None = None
    status: str = "playing"
    log: list[str] = field(default_factory=list)

    @classmethod
    def create(cls, names: list[str], user_ids: list[int | None], bot_flags: list[bool]):
        if not 2 <= len(names) <= 4 or not (len(names) == len(user_ids) == len(bot_flags)):
            raise ValueError("A Ludo match needs 2–4 players.")
        return cls([Player(n, COLORS[i], user_ids[i], bot_flags[i]) for i, n in enumerate(names)])

    def legal_moves(self, player_index: int, roll: int) -> list[int]:
        player = self.players[player_index]
        moves = []
        for i, progress in enumerate(player.tokens):
            if progress == FINISH:
                continue
            if progress == -1:
                if roll == 6:
                    moves.append(i)
            elif progress + roll <= FINISH:
                moves.append(i)
        return moves

    def roll(self) -> tuple[int, str]:
        if self.status != "playing" or self.winner is not None:
            raise ValueError("This match has finished.")
        player = self.players[self.current]
        value = random.randint(1, 6)
        if value == 6:
            player.consecutive_sixes += 1
            if player.consecutive_sixes == 3:
                player.consecutive_sixes = 0
                self.last_roll = None
                self.log.append(f"{player.name} rolled three consecutive sixes and lost the turn.")
                self._next_turn()
                return value, "three_sixes"
        else:
            player.consecutive_sixes = 0
        self.last_roll = value
        self.log.append(f"{player.name} rolled {value}.")
        return value, "rolled"

    def move(self, token_index: int) -> dict:
        if self.last_roll is None:
            raise ValueError("Roll the dice first.")
        player = self.players[self.current]
        if token_index not in self.legal_moves(self.current, self.last_roll):
            raise ValueError("That token cannot move.")
        roll = self.last_roll
        old = player.tokens[token_index]
        new = 0 if old == -1 else old + roll
        player.tokens[token_index] = new
        captured = []
        if new < 51:
            square = (START_OFFSETS[self.current] + new) % 52
            if square not in SAFE_SQUARES:
                for p_index, opponent in enumerate(self.players):
                    if p_index == self.current:
                        continue
                    for other_token, progress in enumerate(opponent.tokens):
                        if progress >= 0 and progress < 51:
                            other_square = (START_OFFSETS[p_index] + progress) % 52
                            if other_square == square:
                                opponent.tokens[other_token] = -1
                                captured.append((opponent.name, other_token + 1))
        if all(x == FINISH for x in player.tokens):
            self.winner = self.current
            self.status = "finished"
            self.log.append(f"{player.name} won the Ludo match!")
        self.last_roll = None
        extra_turn = roll == 6 and self.winner is None
        if not extra_turn:
            player.consecutive_sixes = 0
            self._next_turn()
        self.log.append(f"{player.name} moved token {token_index + 1}.")
        return {"captured": captured, "finished": self.winner == self.current, "extra_turn": extra_turn}

    def pass_if_no_moves(self) -> bool:
        if self.last_roll is None:
            return False
        if self.legal_moves(self.current, self.last_roll):
            return False
        name = self.players[self.current].name
        self.log.append(f"{name} had no legal move; the turn passed.")
        self.last_roll = None
        self.players[self.current].consecutive_sixes = 0
        self._next_turn()
        return True

    def _next_turn(self):
        self.current = (self.current + 1) % len(self.players)

    def choose_bot_move(self) -> int | None:
        legal = self.legal_moves(self.current, self.last_roll or 0)
        if not legal:
            return None
        # Prefer a move that captures, then getting a token out, then advancing.
        def score(token_index: int) -> tuple[int, int, int]:
            p = self.players[self.current]
            old = p.tokens[token_index]
            new = 0 if old == -1 else old + (self.last_roll or 0)
            capture = 0
            if new < 51:
                square = (START_OFFSETS[self.current] + new) % 52
                if square not in SAFE_SQUARES:
                    for j, other in enumerate(self.players):
                        if j != self.current:
                            capture += sum(1 for v in other.tokens if 0 <= v < 51 and (START_OFFSETS[j] + v) % 52 == square)
            return (capture, int(old == -1), new)
        return max(legal, key=score)

    def to_dict(self) -> dict:
        return {
            "players": [p.__dict__ for p in self.players],
            "current": self.current, "last_roll": self.last_roll,
            "winner": self.winner, "status": self.status, "log": self.log[-20:],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LudoGame":
        players = [Player(**p) for p in data["players"]]
        return cls(players, data["current"], data.get("last_roll"), data.get("winner"),
                   data.get("status", "playing"), data.get("log", []))
