Feature: Retune rules
  A hard rule means the game never rolls an outcome: it is not offered.
  A soft rule means the outcome may not roll: it is still offered, flagged with a confidence
  level, and the player checks it in the in-game preview.

  # --- Hard rules ---------------------------------------------------------------------------

  @R-RET-01
  Scenario: Line 1 is never retuned
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    Then line 1 offers nothing
    And lines 2, 3, 4 and 5 offer outcomes

  @R-RELAY-01
  Scenario: A relayed piece is never retuned
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    And it is relayed
    Then no line offers anything

  @R-RET-02
  Scenario: Once a piece has an R line, only that line is retuned
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    And it was retuned on line 3
    Then only line 3 offers outcomes

  @R-RET-05b
  Scenario: The current line never rolls
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    Then line 3 does not offer "Agility"

  @R-RET-04
  Scenario Outline: Each library rolls only its list, with Max Formless on weapons (every slot that is not armor)
    Given a <slot> with lines "<lines>"
    Then line 5 with <library> offers exactly "<outcomes>"

    Examples:
      | slot   | lines                                      | library    | outcomes                                                     |
      | Bracer | Crit, Power, Agility, Max Phys, Vs. Player | Bellstrike | Power, Momentum, Max Phys, Max Bellstrike, Crit, Affinity    |
      | Bracer | Crit, Power, Agility, Max Phys, Vs. Player | Silkbind   | Power, Agility, Min Phys, Max Phys, Max Silkbind, Crit       |
      | Bracer | Crit, Power, Agility, Max Phys, Vs. Player | Stonesplit | Power, Agility, Min Phys, Max Phys, Max Stonesplit, Crit     |
      | Spear  | Max Phys, Power, Crit, Agility, Momentum   | Stonesplit | Power, Agility, Min Phys, Max Phys, Max Formless, Crit       |
      | Fan    | Max Phys, Power, Crit, Agility, Fan %      | Bamboocut  | Power, Agility, Min Phys, Max Phys, Max Formless, Crit       |
      | Sword  | Max Phys, Power, Crit, Agility, Art of Sword DMG Boost | Silkbind | Power, Agility, Min Phys, Max Phys, Max Formless, Crit |

  @R-ORIG-01 @R-RET-05e
  Scenario: Origin-only lines and path Min never roll
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    Then no line offers an origin-only line or a path Min

  @R-RET-05e
  Scenario: Another path Max may roll on a piece that already has one
    Given a Bracer with lines "Power, Max Silkbind, Crit, Agility, Vs. Player"
    And it was retuned on line 4
    Then line 4 offers "Max Bamboocut" without flags

  # --- Soft rules ---------------------------------------------------------------------------

  @R-RET-05d
  Scenario: A line already in lines 2 to 5 is offered, flagged likely
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    Then line 5 offers "Power" flagged "already in lines 2–5" (likely)

  @R-LIM-02
  Scenario: Repeating line 1 is not flagged
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    Then line 5 offers "Crit" without flags

  @R-RET-05c
  Scenario: An outcome recorded as already retuned out is offered, flagged uncertain
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    And it was retuned on line 5
    And "Max Silkbind" was recorded as already retuned out
    Then line 5 offers "Max Silkbind" flagged "recorded as already retuned out" (uncertain)

  @R-RET-05a
  Scenario: An incomplete R-line history flags every outcome, uncertain
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    And it was retuned on line 5
    And its retune history is incomplete
    Then every outcome of line 5 is flagged "R-line history incomplete" (uncertain)

  @R-LIM-01
  Scenario Outline: A second Max Phys or Power on a Helm or Chest is offered, flagged likely; the first is not
    Given a <slot> with lines "<lines>"
    Then line 5 offers "<outcome>" <flag>

    Examples:
      | slot  | lines                                          | outcome  | flag                                                       |
      | Helm  | Power, Crit, Agility, Momentum, All Mystic     | Power    | flagged "Helm/Chest limit (1 Max Phys, 1 Power)" (likely) |
      | Chest | Power, Crit, Agility, Momentum, All Mystic     | Power    | flagged "Helm/Chest limit (1 Max Phys, 1 Power)" (likely) |
      | Disc  | Power, Crit, Agility, Momentum, All Martial    | Power    | without flags                                              |
      | Helm  | Max Phys, Crit, Agility, Momentum, All Mystic  | Max Phys | flagged "Helm/Chest limit (1 Max Phys, 1 Power)" (likely) |
      | Chest | Max Phys, Crit, Agility, Momentum, All Mystic  | Max Phys | flagged "Helm/Chest limit (1 Max Phys, 1 Power)" (likely) |
      | Helm  | Crit, Agility, Momentum, Affinity, All Mystic  | Power    | without flags                                              |
      | Chest | Crit, Agility, Momentum, Affinity, All Mystic  | Max Phys | without flags                                              |

  @R-VER-04
  Scenario: Only hard rules take an outcome away
    Given a Bracer with lines "Crit, Power, Agility, Max Phys, Vs. Player"
    And it was retuned on line 3
    And "Max Silkbind, Min Phys" was recorded as already retuned out
    And its retune history is incomplete
    Then line 3 offers everything the libraries list except "Agility"
