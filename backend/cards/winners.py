"""Who wins, how often, and how long they keep it up. All of it goes by main brackets."""

import pandas as pd
from settings import option

from cards.shared import event_columns, mains

# where a double-elimination bracket's top 8 can end. two people share 5th, and two share 7th
TOP_8 = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 7: "7th"}


def winners(v):
    placings = v.main_placings.drop_duplicates(["bracket", "person"])
    table = pd.DataFrame(index=placings.person.unique())
    for place, name in TOP_8.items():
        table[name] = placings.person[placings.place == place].value_counts()
    # a round robin can also end with a 6th or 8th, so this can be more than the rest add up to
    table["Top 8s"] = placings.person[placings.place <= 8].value_counts()
    table["Events"] = v.attendance.person.value_counts()
    table = table.fillna(0).astype(int)
    table = table[table["Top 8s"] > 0].sort_values(list(TOP_8.values()), ascending=False)

    table["Main"] = mains(v)
    table["Main icon"] = table.Main.map(v.icon)
    table = table.rename_axis("person").reset_index()
    table["_person"] = table.person  # so the site can list the brackets behind a number
    return v.with_names(table, "person", "Player")


def win_streaks(v):
    """Wins in a row at one series. An event with no winner on record ends a streak."""
    streaks = []
    for series, events in v.events.groupby("series"):
        champion = None
        for event in events.sort_values("date", kind="stable").itertuples():
            if pd.isna(event.winner):
                champion = None
            elif event.winner == champion:
                streaks[-1]["Wins"] += 1
                streaks[-1]["Through"] = event.date
            else:
                champion = event.winner
                streak = {"person": champion, "Series": series, "Wins": 1}
                streaks.append({**streak, "From": event.date, "Through": event.date})

    table = pd.DataFrame([streak for streak in streaks if streak["Wins"] >= 2])
    if table.empty:
        return None
    table = table.sort_values("Wins", ascending=False, kind="stable")
    return v.with_names(table, "person", "Player")


def first_wins(v):
    """Each player's first win, oldest first."""
    won = v.events.dropna(subset=["winner"]).sort_values("date", kind="stable")
    first = won.drop_duplicates("winner")[["date", "name", "link", "winner"]]
    return v.with_names(event_columns(first), "winner", "Player")


def consistency(v):
    """How often someone makes top 8, for people who've been in enough main brackets to say."""
    placings = v.main_placings.drop_duplicates(["bracket", "person"])
    table = pd.DataFrame(
        {
            "Events": placings.person.value_counts(),
            "Top 8s": placings.person[placings.place <= 8].value_counts(),
        }
    )
    table = table.fillna(0).astype(int)
    table = table[table.Events >= option("cards", "consistency_brackets", 10)]
    table["Top 8 %"] = (100 * table["Top 8s"] / table.Events).round(1)
    table = table.sort_values(["Top 8 %", "Events"], ascending=False)
    return v.with_names(table.rename_axis("person").reset_index(), "person", "Player")


def other_brackets(v):
    """Winners of the singles brackets that aren't the main one, like redemption and squad strike."""
    side = v.brackets[v.brackets.singles & ~v.brackets.main]
    side = side.assign(winner=side.bracket.map(v.t.winners)).sort_values("date", ascending=False)
    table = side[["date", "name", "link", "bracket_name", "entrants", "winner"]]
    table = table.rename(columns={"bracket_name": "Bracket", "entrants": "Entrants"})
    return v.with_names(event_columns(table), "winner", "Winner")
