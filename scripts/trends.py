#!/usr/bin/env python3
"""Keep 7 days of headlines and write data/trends.json (no AI). Standard library only."""
import json, re
from datetime import datetime, timezone, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
STOP = set("""a about after again against ahead all also amid an and another are as at back be been before best big
but by can could day days did do does down during first for from get gets had has have he her here his how i if in
into is it its just key last latest less like live make makes man may more most new news next no not now of off on
one only or our out over own say says said see set she should show shows so some still take than that the their them
then there these they this those three through time to today top two under up us use using video watch was way we
week were what when where which while who why will with woman women men world would year years you your report
reports update updates cup final match win wins vs test india indian monday tuesday wednesday thursday friday
saturday sunday january february march april june july august september october november december
ai city south north east west court house league cm fg pm bbc police government govt minister president state high
school people home deal live-updates bill sabha lok mp mps mla mlas sp uk us eu fa russian british american
chinese israeli rahul""".split())
COUNTRY_WORDS = {"IN": {"india"}, "US": {"america", "american"}, "GB": {"uk", "britain", "british"},
                 "AU": {"australia", "australian"}, "CA": {"canada", "canadian"}, "PK": {"pakistan", "pakistani"},
                 "NG": {"nigeria", "nigerian"}, "ZA": {"africa", "african", "south africa"}}

def terms(title):
    """Names in a headline: capitalised words and pairs of them."""
    found, run = set(), []
    for word in re.findall(r"[A-Za-z][A-Za-z0-9\-]*|[.:;,!?|()\"]", title) + ["."]:
        if word[0].isupper() and word.lower() not in STOP and len(word) > 1:
            run.append(word)
            continue
        found.update(run)
        found.update(" ".join(p) for p in zip(run, run[1:]))
        run = []
    return found

def top_topics(stories, ignore):
    groups = {}
    for a in stories:
        for t in terms(a["title"]):
            if t.lower() not in ignore:
                groups.setdefault(t.lower(), {"name": t, "stories": []})["stories"].append(a)
    ranked = sorted(groups.values(), key=lambda g: (len({a["source"] for a in g["stories"]}), len(g["stories"]),
                                                   " " in g["name"]), reverse=True)
    out, used = [], []
    for g in ranked:
        links = {a["link"] for a in g["stories"]}
        sources = len({a["source"] for a in g["stories"]})
        if sources < 2 or len(links) < 3 or any(len(links & u) > 0.5 * len(links) for u in used):
            continue
        used.append(links)
        newest = sorted(g["stories"], key=lambda a: a["published"], reverse=True)
        out.append({"name": g["name"], "count": len(links), "sources": sources,
                    "level": "High" if sources >= 4 else "Medium" if sources == 3 else "Low",
                    "stories": [{k: a[k] for k in ("title", "link", "source")} for a in newest[:3]]})
        if len(out) == 8:
            break
    return out

def main():
    news = json.loads((DATA / "news.json").read_text(encoding="utf-8"))
    path = DATA / "history.json"
    history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    buckets = {"ai": news["ai"] + news["aitech"], "intl": news["intl"], "sports": news["sports"]}
    buckets.update({"national:" + cc: v for cc, v in news["national"].items()})
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=7)
    trends = {}
    for name, items in buckets.items():
        kept = {a["link"]: a for a in history.get(name, [])}
        kept.update({a["link"]: {k: a[k] for k in ("title", "link", "source", "published")} for a in items})
        history[name] = [a for a in kept.values() if datetime.fromisoformat(a["published"]) >= cutoff]
        ignore = COUNTRY_WORDS.get(name.partition(":")[2], set())
        trends[name] = top_topics(history[name], ignore)
    path.write_text(json.dumps(history, ensure_ascii=False), encoding="utf-8")
    (DATA / "trends.json").write_text(json.dumps(
        {"generated_at": now.isoformat(timespec="seconds"), "sections": trends}, ensure_ascii=False), encoding="utf-8")
    for name, t in trends.items():
        print(name, [x["name"] for x in t])

if __name__ == "__main__":
    main()
