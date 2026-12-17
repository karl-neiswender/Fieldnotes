# Next stop (2026-12-17)

`Mockup.html`: one suggestion on Home, from your own notes. Karl picked A (2026-12-17); built in `NextStop.lua`.

- A, card (recommended): place, what is there, skill; profession icons switch it.
- B, one line. C, inside the profession rows with a pin button.

Proposed rules:
- This character's skill, with spots from every character on the account. Show and When do not change it,
  so it sits above them.
- A zone fits when you can gather something there and its hardest vein, herb or skin (FN.ZoneSkill) is no
  more than 50 below your skill. Fishing: any water your skill, lure and pole can handle.
- Among zones that fit, the busiest hot spot wins. At 300, the busiest of all.
- Nothing fits: name a zone that does, only if you have notes of any kind there (zone data knows nothing of
  faction or danger). No such zone: hide it.
- At a rank's cap: visit a trainer. No notes: hidden.
- A click opens the zone on that profession's page, pings the spot, and sets a waypoint where M.CanWaypoint.
- Skinning, Mining, Herbalism and Fishing only: the others have no skill.

Changed while building:
- Fit is judged gather by gather, not by a zone's range (a zone can suit you while the spot in it holds only
  iron you can't mine): each counts by its chance to raise your skill (orange 1, yellow 0.75, green 0.25).
  The 50-below rule is only used to pick a zone to try.
- The other faction's home zones are left out unless this character has gathered there.
- The card shows in the panel beside the map, not on the full-screen map's toolbar.

Numbers and spots in the mockup are made up. Segoe UI stands in for the game's font.
