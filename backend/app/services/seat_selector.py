from dataclasses import dataclass
from ..database import get_db
from ..services.inventory import get_seat_statuses
from ..models import RecommendCandidate


@dataclass
class SeatInfo:
    id: str
    row_number: int
    col_number: int
    seat_label: str
    center_score: float
    view_score: float
    is_aisle: bool
    price: float


async def recommend_seats(
    event_id: str,
    count: int,
    section_id: str | None = None,
    prefer_center: bool = True,
) -> list[RecommendCandidate]:
    db = await get_db()
    statuses = await get_seat_statuses(event_id)

    query = "SELECT * FROM seats WHERE event_id = ?"
    params: list = [event_id]
    if section_id:
        query += " AND section_id = ?"
        params.append(section_id)
    query += " ORDER BY section_id, row_number, col_number"

    cursor = await db.execute(query, params)
    rows = await cursor.fetchall()

    # Build map: section -> row -> list of SELLABLE available seats only
    # Skip any seat that isn't available (locked/sold/disabled)
    seat_map: dict[str, dict[int, list[SeatInfo]]] = {}
    for row in rows:
        sid = row["section_id"]
        rn = row["row_number"]
        status = statuses.get(row["id"], "available")
        if status != "available":
            continue  # skip unsellable seats entirely
        seat_map.setdefault(sid, {}).setdefault(rn, []).append(SeatInfo(
            id=row["id"], row_number=rn, col_number=row["col_number"],
            seat_label=row["seat_label"], center_score=row["center_score"],
            view_score=row["view_score"], is_aisle=bool(row["is_aisle"]),
            price=row["price"],
        ))

    candidates: list[RecommendCandidate] = []

    for sid, rows_map in seat_map.items():
        cursor2 = await db.execute("SELECT row_count, seats_per_row FROM sections WHERE id = ?", (sid,))
        sec_info = await cursor2.fetchone()
        total_rows = sec_info["row_count"] if sec_info else 10

        for rn, seats_in_row in rows_map.items():
            runs = _find_consecutive_runs(seats_in_row, count)
            for run in runs:
                for wi in range(len(run) - count + 1):
                    window = run[wi:wi + count]
                    score = _compute_score(window, rn, total_rows, prefer_center)
                    candidates.append(RecommendCandidate(
                        seats=[s.id for s in window],
                        score=round(score, 4),
                        row_number=rn,
                        section_id=sid,
                        labels=[s.seat_label for s in window],
                    ))

    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates[:5]


def _find_consecutive_runs(seats: list[SeatInfo], min_length: int) -> list[list[SeatInfo]]:
    """Find runs of physically adjacent seats by verifying col_number diff == 1.

    Seats are already filtered to available-only. We group them into maximal
    subsequences where each pair has col_number difference of exactly 1.
    Only returns runs of length >= min_length.
    """
    if not seats:
        return []

    runs: list[list[SeatInfo]] = []
    current_run: list[SeatInfo] = [seats[0]]

    for i in range(1, len(seats)):
        if seats[i].col_number == seats[i - 1].col_number + 1:
            current_run.append(seats[i])
        else:
            if len(current_run) >= min_length:
                runs.append(current_run)
            current_run = [seats[i]]

    if len(current_run) >= min_length:
        runs.append(current_run)

    return runs


def _compute_score(
    window: list[SeatInfo],
    row_number: int,
    total_rows: int,
    prefer_center: bool,
) -> float:
    avg_center = sum(s.center_score for s in window) / len(window)
    avg_view = sum(s.view_score for s in window) / len(window)
    has_aisle = window[0].is_aisle or window[-1].is_aisle
    aisle_bonus = 1.0 if has_aisle else 0.0
    row_pref = 1.0 - 0.5 * (row_number - 1) / max(total_rows - 1, 1)

    w_center = 0.40 if prefer_center else 0.20
    w_view = 0.30
    w_aisle = 0.15
    w_row = 0.15

    return (w_center * avg_center + w_view * avg_view +
            w_aisle * aisle_bonus + w_row * row_pref)
