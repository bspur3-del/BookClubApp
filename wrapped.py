import statistics
from collections import defaultdict

from flask import Blueprint, render_template

from models import Book, MONTH_NAMES, APPROVAL_THRESHOLD

wrapped_bp = Blueprint("wrapped", __name__)

WRAPPED_YEAR = 2026
MONTH_ABBR = [m[:3] for m in MONTH_NAMES]


def build_wrapped(year=WRAPPED_YEAR):
    """Collect the highlight stats for one year of monthly books."""
    books = Book.query.filter_by(year=year).order_by(Book.month, Book.id).all()
    books = [b for b in books if not b.is_upcoming and b.ratings]
    if not books:
        return None

    info = []
    for b in books:
        vals = [r.rating for r in b.ratings]
        avg = sum(vals) / len(vals)
        hi = max(b.ratings, key=lambda r: r.rating)
        lo = min(b.ratings, key=lambda r: r.rating)
        info.append({
            "title": b.title,
            "author": b.author,
            "month": b.month,
            "month_name": MONTH_NAMES[b.month],
            "month_abbr": MONTH_ABBR[b.month],
            "avg": avg,
            "n": len(vals),
            "approved": avg >= APPROVAL_THRESHOLD,
            "nominators": b.nominators_display(),
            "spread": statistics.pstdev(vals) if len(vals) >= 3 else None,
            "low": lo.rating, "low_name": lo.member.name,
            "high": hi.rating, "high_name": hi.member.name,
            "_book": b,
        })

    n_books = len(info)
    all_ratings = [(r.member.name, r.rating, i["avg"]) for i in info for r in i["_book"].ratings]
    n_ratings = len(all_ratings)
    club_avg = sum(r for _, r, _ in all_ratings) / n_ratings
    readers = {name for name, _, _ in all_ratings}

    approved_count = sum(1 for i in info if i["approved"])
    approved_pct = round(100 * approved_count / n_books)

    # Longest run of back-to-back approved books
    best_streak, run = 0, 0
    for i in info:
        run = run + 1 if i["approved"] else 0
        best_streak = max(best_streak, run)

    ranked = sorted(info, key=lambda i: i["avg"], reverse=True)
    top = ranked[0]
    top5 = ranked[:5]
    lowest = ranked[-1] if n_books > 1 else None

    spread_books = [i for i in info if i["spread"] is not None]
    divisive = unanimous = None
    if spread_books:
        divisive = max(spread_books, key=lambda i: i["spread"])
        unanimous = min(spread_books, key=lambda i: i["spread"])
        if divisive["spread"] == 0:
            divisive = None
        if unanimous is divisive:
            unanimous = None

    # Reader awards
    by_member = defaultdict(list)
    for name, rating, book_avg in all_ratings:
        by_member[name].append((rating, book_avg))
    min_needed = min(5, n_books)
    qualified = {
        name: {
            "name": name,
            "count": len(vals),
            "avg": sum(r for r, _ in vals) / len(vals),
            "dev": sum(abs(r - a) for r, a in vals) / len(vals),
        }
        for name, vals in by_member.items() if len(vals) >= min_needed
    }
    awards = None
    if len(qualified) >= 2:
        generous = max(qualified.values(), key=lambda m: m["avg"])
        tough = min(qualified.values(), key=lambda m: m["avg"])
        hot = max(qualified.values(), key=lambda m: m["dev"])
        loyal = max(by_member.items(), key=lambda kv: (len(kv[1]), kv[0]))
        if generous["name"] != tough["name"]:
            awards = {
                "generous": generous,
                "tough": tough,
                "hot": hot,
                "loyal": {"name": loyal[0], "count": len(loyal[1])},
            }

    # Best nominator (prefer people with 2+ picks this year)
    noms = defaultdict(list)
    for i in info:
        for m in i["_book"].nominators:
            noms[m.name].append(i)
    nominator = None
    if noms:
        pool = {k: v for k, v in noms.items() if len(v) >= 2} or noms
        name, picks = max(pool.items(), key=lambda kv: sum(p["avg"] for p in kv[1]) / len(kv[1]))
        nominator = {
            "name": name,
            "avg": sum(p["avg"] for p in picks) / len(picks),
            "picks": picks,
        }

    # Month-by-month rating arc (SVG coordinates)
    width, height, pad = 300, 150, 22
    avgs = [i["avg"] for i in info]
    ymin, ymax = min(avgs) - 0.25, max(avgs) + 0.25
    dots = []
    for idx, i in enumerate(info):
        x = width / 2 if n_books == 1 else pad + idx * (width - 2 * pad) / (n_books - 1)
        y = pad + (ymax - i["avg"]) / (ymax - ymin) * (height - 2 * pad)
        dots.append({"x": round(x, 1), "y": round(y, 1), "label": i["month_abbr"], "avg": i["avg"]})
    arc = {
        "width": width,
        "height": height,
        "path": " ".join(("M" if k == 0 else "L") + f"{d['x']},{d['y']}" for k, d in enumerate(dots)),
        "dots": dots,
        "best": max(info, key=lambda i: i["avg"]),
    }

    upcoming = (
        Book.query.filter(Book.is_upcoming.is_(True))
        .order_by(Book.meeting_date, Book.id)
        .all()
    )
    next_up = [
        {"title": b.title, "author": b.author, "date": b.meeting_date_display()}
        for b in upcoming
    ][:3]

    return {
        "year": year,
        "n_books": n_books,
        "n_ratings": n_ratings,
        "n_readers": len(readers),
        "club_avg": club_avg,
        "approved_count": approved_count,
        "approved_pct": approved_pct,
        "streak": best_streak,
        "top": top,
        "top5": top5,
        "lowest": lowest,
        "divisive": divisive,
        "unanimous": unanimous,
        "awards": awards,
        "nominator": nominator,
        "arc": arc,
        "next_up": next_up,
        "threshold": APPROVAL_THRESHOLD,
    }


@wrapped_bp.route("/wrapped")
def wrapped_page():
    return render_template("wrapped.html", year=WRAPPED_YEAR, w=build_wrapped(WRAPPED_YEAR))