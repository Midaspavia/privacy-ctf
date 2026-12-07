"""GameService: one method per action of the player. The routes (app/routes.py) only call these.

It puts the other parts together:
    content     content.db: texts, tables, hashed answers, sealed texts (app/content/reader.py)
    store       game.db: solved challenges with their keys, wrong answers (app/storage/)
    sandbox     runs the SQL of the player (app/sandbox/)
    rules       open/locked, hints, waiting time (rules.py)

A challenge counts as solved when game.db holds its key and the key opens its solution in
content.db (docs/backend-entscheide.md, section 25). Everything sealed is opened with these keys.
"""

from __future__ import annotations

from datetime import datetime, timezone

from .. import schemas
from ..content.highlights import split_highlights, without_highlights
from ..content.model import DIFFICULTIES
from ..content.reader import ChallengeContent, ChallengeInfo, ContentDB, SolutionContent
from ..errors import ApiError
from ..sandbox import Limits, SandboxError, Tables, sandbox_for
from ..shop.rows import with_purchases
from ..storage import Progress, Store
from . import rules


class GameService:
    def __init__(self, content: ContentDB, store: Store, limits: Limits = Limits()):
        self.content = content
        self.store = store
        self.limits = limits

    # -- the actions, in the order of frontend/API.md --

    def start_session(self, code: str) -> schemas.SessionInfo:
        return schemas.SessionInfo(code=code, created=self.store.add_player(code))

    def storylines(self, code: str) -> list[schemas.Storyline]:
        solved = self._progress(code).solved
        result = []
        for storyline in self.content.storylines():
            infos = [self.content.find(cid) for cid in storyline.challenge_ids]
            result.append(
                schemas.Storyline(
                    id=storyline.id,
                    title=storyline.title,
                    difficulty=_difficulty_range([info.difficulty for info in infos]),
                    blurb=storyline.blurb,
                    challenges=[
                        schemas.ChallengeSummary(
                            id=info.id,
                            title=info.title,
                            difficulty=info.difficulty,
                            status=rules.status(info, solved),
                        )
                        for info in infos
                    ],
                )
            )
        return result

    def challenge(self, code: str, challenge_id: str) -> schemas.Challenge:
        info, progress = self._open(code, challenge_id)
        content = self.content.open_content(info, progress.keys.get(info.previous_id))
        status = rules.status(info, progress.solved)
        wrong = progress.wrong(info.id)
        earlier = self.content.storyline(info.storyline_id).challenge_ids[: info.position]
        return schemas.Challenge(
            id=info.id,
            storylineId=info.storyline_id,
            storylineTitle=self.content.storyline(info.storyline_id).title,
            title=info.title,
            difficulty=info.difficulty,
            status=status,
            story=content.story,
            facts=[
                schemas.Fact(label=f.label, value=f.value, notebook=f.notebook)
                for f in content.facts
            ],
            task=content.task,
            answerLabel=content.answer_label,
            placeholder=content.placeholder,
            starterSql=content.starter_sql,
            tables=_table_infos(content, self.content.tables_for(info)),
            rules=list(content.rules),
            hasShop=content.shop is not None,
            notebook=self._notebook(progress, [self.content.find(cid) for cid in earlier]),
            wrongAnswers=wrong,
            hints=rules.unlocked_hints(content.hints, wrong),
            solution=(
                _solution(info, self.content.open_solution(info, progress.keys[info.id]))
                if status == "solved"
                else None
            ),
        )

    def run_query(self, code: str, challenge_id: str, sql: str) -> schemas.QueryResponse:
        info, content = self.open_challenge(code, challenge_id)
        tables = self.content.tables_for(info)
        shop = content.shop
        if shop is not None:  # the player's webshop purchases are rows too (app/shop/rows.py)
            tables = with_purchases(tables, shop, self.store.purchases(code, challenge_id))
        try:
            result = sandbox_for(challenge_id, tables, limits=self.limits).run(sql)
        except SandboxError as e:
            raise ApiError(400, str(e)) from None
        return schemas.QueryResponse(**result.as_dict())

    def submit_answer(self, code: str, challenge_id: str, answer: str) -> schemas.AnswerResponse:
        info, progress = self._open(code, challenge_id)
        wait = rules.seconds_to_wait(challenge_id, progress, datetime.now(timezone.utc))
        if wait:  # refused before the check, so an answer while waiting is not checked or counted
            raise ApiError(
                429, f"Too many wrong answers. You can answer again in {_duration(wait)}."
            )
        key = self.content.key_for(info, answer)  # None = wrong
        progress = self.store.record_answer(code, challenge_id, key is not None, key)
        wrong = progress.wrong(challenge_id)
        content = self.content.open_content(info, progress.keys.get(info.previous_id))
        return schemas.AnswerResponse(
            correct=key is not None,
            wrongAnswers=wrong,
            hints=rules.unlocked_hints(content.hints, wrong),
            solution=_solution(info, self.content.open_solution(info, key)) if key else None,
        )

    def notebook(self, code: str) -> list[schemas.NotebookEntry]:
        return self._notebook(self._progress(code), self.content.challenges())

    def reset_progress(self, code: str) -> None:
        self.store.reset(code)

    def reset_challenge(self, code: str, challenge_id: str) -> None:
        """Forgets a solved challenge and all later ones of its storyline: they are opened
        with its key. Only solved, so a reset cannot skip the waiting time of wrong answers."""
        info = self.content.find(challenge_id)
        if info is None:
            raise ApiError(404, "Unknown challenge")
        if challenge_id not in self._progress(code).solved:
            raise ApiError(400, "Only a solved challenge can be reset.")
        later = self.content.storyline(info.storyline_id).challenge_ids[info.position :]
        self.store.reset(code, list(later))

    def open_challenge(self, code: str, challenge_id: str) -> tuple[ChallengeInfo, ChallengeContent]:
        """The challenge and its opened content, for the webshop (app/shop/service.py) and the
        query. 404 if unknown, 403 if locked."""
        info, progress = self._open(code, challenge_id)
        return info, self.content.open_content(info, progress.keys.get(info.previous_id))

    # -- helpers --

    def _notebook(
        self, progress: Progress, infos: list[ChallengeInfo]
    ) -> list[schemas.NotebookEntry]:
        """The notes of the solved challenges among `infos`, in the same order."""
        return [
            _notebook_entry(info, self.content.open_solution(info, progress.keys[info.id]).note)
            for info in infos
            if info.id in progress.solved
        ]

    def _progress(self, code: str) -> Progress:
        """The progress of the player, without keys that no longer open their solution.

        That happens when an answer changed with an update of content.db (section 18), or when
        game.db was edited by hand. Such a key is deleted: the challenge must be solved again,
        and its wrong answers count again (section 25).
        """
        progress = self.store.progress(code)
        stale = [cid for cid, key in progress.keys.items() if not self._opens(cid, key)]
        if stale:
            self.store.forget_keys(code, stale)
            progress = self.store.progress(code)
        return progress

    def _opens(self, challenge_id: str, key: bytes) -> bool:
        info = self.content.find(challenge_id)
        if info is None:  # the challenge was removed with an update
            return False
        try:
            self.content.open_solution(info, key)
        except ValueError:
            return False
        return True

    def _open(self, code: str, challenge_id: str) -> tuple[ChallengeInfo, Progress]:
        """The challenge and the progress of the player. 404 if unknown, 403 if locked."""
        info = self.content.find(challenge_id)
        if info is None:
            raise ApiError(404, "Unknown challenge")
        progress = self._progress(code)
        if rules.status(info, progress.solved) == "locked":
            raise ApiError(403, "This challenge is still locked. Solve the previous one first.")
        return info, progress


def _duration(seconds: int) -> str:
    """4 min 12 s, or 42 s."""
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes} min {seconds} s" if minutes else f"{seconds} s"


def _table_infos(content: ChallengeContent, tables: Tables) -> list[schemas.TableInfo]:
    """The schema panel: names and types of the challenge's tables, plus the notes per column."""
    return [
        schemas.TableInfo(
            name=name,
            columns=[
                schemas.Column(
                    name=column["name"],
                    type=column["type"],
                    note=content.column_notes.get(f"{name}.{column['name']}"),
                )
                for column in table["columns"]
            ],
        )
        for name, table in tables.items()
    ]


def _difficulty_range(levels: list[str]) -> str:
    """"Easy → Hard": the easiest and the hardest challenge of a storyline. "Hard" if all are."""
    ordered = sorted(set(levels), key=DIFFICULTIES.index)
    return ordered[0] if len(ordered) == 1 else f"{ordered[0]} → {ordered[-1]}"


def _note_parts(note: str) -> list[schemas.NotePart]:
    """The note in parts, the values between ** highlighted (app/content/highlights.py)."""
    return [schemas.NotePart(text=text, highlight=h) for text, h in split_highlights(note)]


def _notebook_entry(info: ChallengeInfo, note: str) -> schemas.NotebookEntry:
    return schemas.NotebookEntry(
        challengeId=info.id,
        title=info.title,
        note=without_highlights(note),
        noteParts=_note_parts(note),
    )


def _solution(info: ChallengeInfo, solution: SolutionContent) -> schemas.Solution:
    finale = solution.finale
    return schemas.Solution(
        note=without_highlights(solution.note),
        noteParts=_note_parts(solution.note),
        why=solution.why,
        preventTitle=solution.prevent_title,
        preventText=solution.prevent_text,
        nextChallengeId=info.next_id,
        finale=(
            schemas.Finale(headline=finale.headline, summary=finale.summary, lesson=finale.lesson)
            if finale
            else None
        ),
    )
