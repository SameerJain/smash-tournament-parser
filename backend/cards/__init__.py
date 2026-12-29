"""Every card on the site. Each one is a function that returns a table, and the table is a sheet in the page's file.

To add a card:
  1. write its function in one of the files here. it gets a View (see stats.py) and returns a table, or None to have no
     card
  2. list it in CARDS below, under the name its sheet should have
  3. add that name to SECTIONS in site/layout.js, which says where on the page it goes
  4. it shows as a plain table. for a chart, give it a function in site/code/cards/ and list that in site/code/sections.js

What the site does with a table:
  - "Player link" next to "Player" makes the name a link, and "Main icon" puts a picture next to "Main"
  - a column starting with _ isn't shown. those are for charts, maps and looking people up
"""

from cards.attendance import attendance, biggest_events, by_month, by_weekday, unique_players, years
from cards.characters import characters, characters_by_year
from cards.community import also_plays_at, plays_elsewhere, series, tos
from cards.doubles import doubles, doubles_by_partner, doubles_results
from cards.lists import character_games, event_players, every_event, next_event
from cards.maps import people_map, usual_venues, venues
from cards.numbers import event_numbers, numbered_runs, numbers, page_numbers
from cards.sets import (
    head_to_head_sets,
    most_head_to_heads,
    notable_upsets,
    set_records,
    upsets,
)
from cards.visits import (
    events_attended,
    most_events,
    newcomers,
    retention,
    return_visits,
    visits_by_year,
)
from cards.winners import consistency, first_wins, other_brackets, win_streaks, winners
from cards.wrapped import wrapped

# worked out once for every view of a page
CARDS = {
    "Wrapped": wrapped,
    "Numbers": numbers,
    "Series history": event_numbers,
    "Numbered runs": numbered_runs,
    "Entrants": attendance,
    "Years": years,
    "Map of where people are from": people_map,
    "Biggest brackets": biggest_events,
    "Cumulative unique players": unique_players,
    "Newcomers by year": newcomers,
    "Events attended": events_attended,
    "Return visits": return_visits,
    "First and second visits": visits_by_year,
    "Retention": retention,
    "Usual venue by year": usual_venues,
    "Venues": venues,
    "By month": by_month,
    "By weekday": by_weekday,
    "Winners": winners,
    "Consecutive wins": win_streaks,
    "Characters": characters,
    "Characters by year": characters_by_year,
    "Most played head-to-heads": most_head_to_heads,
    "Head-to-head sets": head_to_head_sets,
    "Consistency": consistency,
    "Notable upsets": notable_upsets,
    "Upsets": upsets,
    "First tournament wins": first_wins,
    "Set records": set_records,
    "Doubles": doubles,
    "Doubles results": doubles_results,
    "Doubles wins by partner": doubles_by_partner,
    "Side events": other_brackets,
    "Most events": most_events,
    "Series": series,
    "Plays elsewhere too": plays_elsewhere,
    "Also plays at": also_plays_at,
    "TOs": tos,
    "Every event": every_event,
}

# worked out once for the whole page. these get all the tables and the page's events instead of a View
PAGE_CARDS = {
    "Next event": next_event,
    "By the numbers": page_numbers,
    "Event players": event_players,
    "Character games": character_games,
}
