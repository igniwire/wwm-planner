Feature: Library recommendation
  Each library can roll its own list. The odds of a library are the wanted outcomes over what
  it can roll on that line. Flagged outcomes may not roll, so the odds are a range: the first
  number if every flagged outcome really cannot roll, the second if none of them is excluded.

  @R-RET-04
  Scenario: Momentum and Affinity come only from Bellstrike
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    Then line 5 offers "Momentum" only from Bellstrike
    And line 5 offers "Affinity" only from Bellstrike

  @R-RET-04 @R-RET-06
  Scenario: A line Bellstrike cannot roll still has the odds of every library that can
    Given a Bracer with lines "Crit, Precision, DMG vs Boss, Vs. Player, Momentum"
    Then the odds for "Agility" on line 5 are "Silkbind 1 in 6 · Bamboocut 1 in 6 · Stonesplit 1 in 6"

  @R-RET-06
  Scenario: Without flags the odds are a single number
    Given a Bracer with lines "Crit, Precision, DMG vs Boss, Vs. Player, Momentum"
    Then the odds for "Power" on line 5 are "Bellstrike 1 in 5 · Silkbind 1 in 6 · Bamboocut 1 in 6 · Stonesplit 1 in 6"

  @R-RET-06
  Scenario: Flagged outcomes turn the odds into a range
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    Then the odds for "Momentum" on line 5 are "Bellstrike 1 in 4–6"

  @R-RET-06
  Scenario: Libraries are sorted best first and ties keep the library order
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    Then the odds for "Crit" on line 5 are "Silkbind 1 in 3–6 · Bamboocut 1 in 3–6 · Stonesplit 1 in 3–6 · Bellstrike 1 in 4–6"

  @R-RET-06 @R-RET-05a
  Scenario: An incomplete history names no outcome, so it does not narrow the odds
    Given a Bracer with lines "Crit, Precision, DMG vs Boss, Vs. Player, Momentum"
    And it was retuned on line 5
    And its retune history is incomplete
    Then the odds for "Power" on line 5 are "Bellstrike 1 in 5 · Silkbind 1 in 6 · Bamboocut 1 in 6 · Stonesplit 1 in 6"

  @R-RET-06
  Scenario Outline: On the sample sheet, the low end of the range matches the in-game previews
    Given the sample sheet piece "<piece>"
    Then the odds for "<wanted>" on line <line> are "<odds>"

    Examples:
      | piece          | line | wanted   | odds                                                                                 |
      | Colgante G     | 4    | Momentum | Bellstrike 1 in 2–5                                                                  |
      | Bracer E       | 3    | Power    | Silkbind 1 in 1–5 · Bamboocut 1 in 2–5 · Stonesplit 1 in 2–5 · Bellstrike 1 in 4–6   |
      | Bracer P       | 5    | Max Phys | Silkbind 1 in 4–5 · Bamboocut 1 in 4–5 · Stonesplit 1 in 4–5 · Bellstrike 1 in 5–6   |
      | Bracer · H+T+W | 5    | Power    | Silkbind 1 in 3–5 · Bamboocut 1 in 3–5 · Stonesplit 1 in 3–5 · Bellstrike 1 in 5–6   |
