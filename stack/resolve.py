import datetime as dt
import re

from stack.client import search_params_from
from stack.plan import shuffled

ARMS = re.compile(r"\barms?\b", re.IGNORECASE)


def resolve(slots, search, ride):
    used = set()
    resolved = []
    for slot in slots:
        if slot.class_ref:
            found = ride(slot.class_ref)
        elif slot.shuffle:
            found = _draw(search, search_params_from(slot.search_url), slot.title_contains, *slot.shuffle)
        else:
            urls = filter(None, (slot.arms_search_url, slot.search_url))
            found = _pick(search, [search_params_from(url) for url in urls], used)
        used.add(found["id"])
        resolved.append((slot, found["id"], slot.title or found["title"], found["instructor_id"]))
    return resolved


def first_name(name):
    return name.split()[0]


def _pick(search, searches, used):
    for params in searches:
        for attempt in (params, {k: v for k, v in params.items() if k != "has_workout"}):
            for ride in search(attempt):
                if ride["id"] not in used and not _unwanted_arms(params, ride):
                    return ride
    raise LookupError(f"No class left for search {searches}")


def _unwanted_arms(params, ride):
    return params.get("has_cycling_arms") == "false" and ARMS.search(ride["title"])


def _draw(search, params, title_contains, seed, draw, mondays):
    params = {**params, "sort_by": "original_air_time", "desc": "false"}
    rides = [r for r in search(params) if _title_matches(title_contains, r)]
    start, turn, last = 0, 0, None
    while True:
        cutoff = dt.datetime.combine(mondays[start], dt.time(), dt.timezone.utc).timestamp()
        pool = {r["id"]: r for r in rides if r["original_air_time"] < cutoff}
        if not pool:
            raise LookupError(f"No class aired before {mondays[start]} for search {params}")
        order = shuffled(pool, seed, turn, last)
        if draw < start + len(order):
            return pool[order[draw - start]]
        start, turn, last = start + len(order), turn + 1, order[-1]


def _title_matches(title_contains, ride):
    return not title_contains or title_contains.lower() in ride["title"].lower()
