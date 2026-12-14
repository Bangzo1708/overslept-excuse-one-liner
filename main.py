#!/usr/bin/env python3
"""Entrypoint for the make.fun bounty "The Funniest Excuse You Overslept With".

The program writes exactly one line -- a single oversleeping excuse of at
most 120 characters -- to /output/entry.txt, followed by a newline.

Three candidate lines were drafted and scored against the judging brief:
the excuse has to work as an excuse, land a fresh comic turn on first
reading, carry one concrete specific detail instead of a generic alarm or
Monday complaint, and keep the wording tight and rhythmic.  The candidate
table below keeps that scoring visible and deterministic, so the selected
line is chosen by the same rule every run rather than by chance.
"""

import os
import stat
from dataclasses import dataclass
from pathlib import Path

MAX_CHARACTERS = 120
DEFAULT_OUTPUT_PATH = Path("/output/entry.txt")
OUTPUT_ENV_VAR = "ENTRY_OUTPUT_PATH"


@dataclass(frozen=True)
class Candidate:
    """One drafted excuse plus its scores against the brief (0-10 each)."""

    text: str
    works_as_excuse: int
    fresh_turn: int
    first_read_landing: int
    concrete_detail: int
    tight_wording: int

    @property
    def total_score(self) -> int:
        return (
            self.works_as_excuse
            + self.fresh_turn
            + self.first_read_landing
            + self.concrete_detail
            + self.tight_wording
        )


# Drafted candidates, scored by hand against the brief:
#
# 1. The cat-and-mouse line: a dead mouse on the pillow at a stated hour is
#    a concrete, pictureable detail, "the funeral ran long" is the deadpan
#    turn, and missing the bus closes the causal chain in one breath.
# 2. The dream-overtime line: the turn is clever, but the detail is
#    abstract and it never quite explains why the speaker is late.
# 3. The Roomba line: specific and likeable, yet longer, and the closing
#    beat ("we both went back to sleep") is easier to see coming.
CANDIDATES = (
    Candidate(
        text=(
            "My cat left a dead mouse on my pillow at 6 a.m.; "
            "the funeral ran long, so I missed the bus."
        ),
        works_as_excuse=9,
        fresh_turn=9,
        first_read_landing=10,
        concrete_detail=10,
        tight_wording=9,
    ),
    Candidate(
        text=(
            "I dreamed I was already at work being praised for "
            "punctuality, so waking up felt like unpaid overtime."
        ),
        works_as_excuse=6,
        fresh_turn=9,
        first_read_landing=8,
        concrete_detail=5,
        tight_wording=8,
    ),
    Candidate(
        text=(
            "My Roomba got stuck under my bed at dawn, beeping for "
            "rescue; I saved it, then we both went back to sleep."
        ),
        works_as_excuse=8,
        fresh_turn=7,
        first_read_landing=8,
        concrete_detail=9,
        tight_wording=7,
    ),
)


def validate_line(line: str) -> str:
    """Return ``line`` unchanged if it satisfies the entry rules.

    Raises ValueError with a plain reason otherwise.  The rules mirror the
    brief: one line only, no surrounding whitespace, at most 120
    characters, and a closing punctuation mark so the joke lands instead
    of trailing off.
    """
    if not line:
        raise ValueError("entry line must not be empty")
    if line != line.strip():
        raise ValueError("entry line must not have surrounding whitespace")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    if len(line) > MAX_CHARACTERS:
        raise ValueError(
            f"entry is {len(line)} characters; limit is {MAX_CHARACTERS}"
        )
    if line[-1] not in ".!?":
        raise ValueError("entry line must end with closing punctuation")
    if not line.isascii():
        raise ValueError("entry line must be plain ASCII text")
    if "  " in line:
        raise ValueError("entry line must use single spaces only")
    # The brief is anti-cliche: a dead alarm, a snooze button, or a
    # hostage blanket has already been done by other entrants, so any
    # draft leaning on those props is rejected before it can be picked.
    lowered = line.lower()
    for cliche in ("alarm", "snooze", "blanket", "monday", "overslept"):
        if cliche in lowered:
            raise ValueError(f"entry line leans on the cliche {cliche!r}")
    return line


def select_entry(candidates: tuple[Candidate, ...] = CANDIDATES) -> str:
    """Pick the highest-scoring valid candidate, deterministically.

    Ties break toward the shorter line, then toward the earlier draft, so
    repeated runs always produce byte-identical output.
    """
    ranked = sorted(
        candidates,
        key=lambda candidate: (-candidate.total_score, len(candidate.text)),
    )
    for candidate in ranked:
        try:
            return validate_line(candidate.text)
        except ValueError:
            continue
    raise ValueError("no candidate satisfies the entry rules")


def output_path() -> Path:
    """Where the entry is written.

    The grader path is /output/entry.txt.  An environment override exists
    purely so the same code can be exercised locally in a scratch
    directory; with no override set, behaviour is exactly the grader's.
    """
    override = os.environ.get(OUTPUT_ENV_VAR)
    return Path(override) if override else DEFAULT_OUTPUT_PATH


def write_entry(line: str, destination: Path) -> None:
    """Write ``line`` plus one newline to ``destination``.

    Only the file itself is created and chmodded.  The parent directory
    (``/output`` on the grader) is never created, removed, or chmodded --
    it is a mount point owned by another user there, and touching it
    would fail the run.
    """
    destination.write_text(line + "\n", encoding="utf-8")
    try:
        os.chmod(destination, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
    except OSError:
        # Permissions on the file are a courtesy, not part of the entry;
        # a filesystem that refuses chmod must not sink the run.
        pass


def main() -> int:
    line = select_entry()
    write_entry(line, output_path())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
