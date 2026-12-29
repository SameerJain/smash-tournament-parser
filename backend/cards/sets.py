"""Set records, rivalries and upsets, from singles sets. Disqualifications never count."""

import pandas as pd

from cards.shared import event_columns, set_scores
from settings import option

# start.gg's upset factor is how many of these steps apart two seeds are: 1, 2, 3, 4, 5, 7, 9, 13, 17, 25 and so on
SEED_STEPS = [1, 2, 3, 4]
for power in range(2, 12):
    SEED_STEPS += [2**power + 1, 3 * 2 ** (power - 1) + 1]


def most_head_to_heads(v):
    """The pairs who've played the most, with the sets and games between them."""
    date_of = v.brackets.set_index("bracket").date
    pairs = {}
    for row in v.sets.itertuples():
        # a pair is the same one whoever won, so it's always lowest id first
        a, b = sorted([row.winner_person, row.loser_person])
        pair = pairs.setdefault((a, b), {"sets": [0, 0], "games": [0, 0], "last": ""})
        winner = 0 if row.winner_person == a else 1
        pair["sets"][winner] += 1
        pair["last"] = max(pair["last"], date_of[row.bracket])
        if pd.notna(row.winner_score) and pd.notna(row.loser_score):
            pair["games"][winner] += int(row.winner_score)
            pair["games"][1 - winner] += int(row.loser_score)

    most = option("cards", "head_to_heads", 10)
    ranked = sorted(pairs, key=lambda pair: (-sum(pairs[pair]["sets"]), pair))
    rows = []
    for a, b in ranked[:most]:
        pair = pairs[a, b]
        rows.append(
            {
                "a": a,
                "Sets won": "–".join(str(n) for n in pair["sets"]),
                "Games won": "–".join(str(n) for n in pair["games"]),
                "b": b,
                "Sets": sum(pair["sets"]),
                "Last met": pair["last"],
                "_pair": f"{a}|{b}",  # so the site can list the sets behind a number
            }
        )
    if not rows:
        return None
    table = v.with_names(v.with_names(pd.DataFrame(rows), "a", "Player"), "b", "Opponent")
    names = ["Player", "Player link", "Sets won", "Games won", "Opponent", "Opponent link"]
    return table[[*names, "Sets", "Last met", "_pair"]]


def head_to_head_sets(v):
    """Every set between those pairs, newest first."""
    pairs = most_head_to_heads(v)
    if pairs is None:
        return None
    ids = zip(v.sets.winner_person, v.sets.loser_person)
    sets = v.sets.assign(_pair=["|".join(str(person) for person in sorted(pair)) for pair in ids])
    sets = sets[sets._pair.isin(pairs._pair)]
    return set_table(v, sets).sort_values("Date", ascending=False, kind="stable")


def set_records(v):
    """Set win rates, for players with at least a tenth as many sets as the busiest one."""
    table = pd.DataFrame(
        {
            "Won": v.sets.winner_person.value_counts(),
            "Lost": v.sets.loser_person.value_counts(),
        }
    )
    table = table.fillna(0).astype(int)
    if table.empty:
        return None
    played = table.Won + table.Lost
    table["Win %"] = (100 * table.Won / played).round()
    table = table[played >= max(3, round(played.max() / 10))]
    table = table.sort_values(["Win %", "Won"], ascending=False)
    return v.with_names(table.rename_axis("person").reset_index(), "person", "Player")


SET_COLUMNS = ["Winner", "Winner link", "Winner seed", "Score", "Loser", "Loser link"]
SET_COLUMNS += ["Loser seed", "Winner's chance %", "Upset factor", "Date", "Event", "Event link", "_pair"]


def set_table(v, sets):
    """A list of sets with who won, who lost, and where it was."""
    sets = sets.assign(Score=set_scores(sets))
    sets = sets.merge(v.brackets[["bracket", "name", "link", "date"]], on="bracket")
    sets = v.with_names(sets, "winner_person", "Winner")
    sets = v.with_names(sets, "loser_person", "Loser")
    sets = event_columns(sets)
    return sets[[column for column in SET_COLUMNS if column in sets]]


def step_of(seed):
    return sum(step <= seed for step in SEED_STEPS)


def upsets(v):
    """The 50 biggest upsets by seed."""
    sets = v.sets.dropna(subset=["winner_seed", "loser_seed"])
    sets = sets.rename(columns={"winner_seed": "Winner seed", "loser_seed": "Loser seed"})
    factor = sets["Winner seed"].map(step_of) - sets["Loser seed"].map(step_of)
    sets = sets.assign(**{"Upset factor": factor})
    sets = sets[factor > 0].sort_values(["Upset factor", "Winner seed"], ascending=False)
    return set_table(v, sets.head(50))


def notable_upsets(v):
    """Sets won by someone the ratings gave little chance, the longest shots first. ratings.py works out the chance."""
    fewest_sets = v.sets[["winner_before", "loser_before"]].min(axis=1, skipna=False)
    known_players = fewest_sets >= option("cards", "upset_fewest_sets", 10)
    long_shot = v.sets.chance < option("cards", "upset_under", 30) / 100
    sets = v.sets[known_players & long_shot].nsmallest(option("cards", "upsets", 10), "chance")
    return set_table(v, sets.assign(**{"Winner's chance %": (100 * sets.chance).round(1)}))
