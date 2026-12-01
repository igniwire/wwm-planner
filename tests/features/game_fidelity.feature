Feature: Game fidelity (preview corpus)
  Each in-game preview the player shared is a case. An outcome the game showed must be offered:
  hiding it would be a hard failure (too restrictive). An offered outcome the game did not show
  must be flagged by a soft rule. Pieces come from the sample sheet as they were when the
  preview was taken.

  @R-RET-05b @R-RET-05c @R-RET-05d
  Scenario Outline: The optimizer agrees with an in-game preview
    Given the sample sheet piece "<piece>"
    When line <line> is retuned with <library>
    Then every outcome the game showed is offered: "<shown>"
    And every other outcome offered is flagged

    Examples:
      | piece          | line | library    | shown                     |
      | Bracer E       | 3    | Silkbind   | Power                     |
      | Bracer · H+T+W | 5    | Silkbind   | Max Silkbind, Crit, Power |
      | Colgante G     | 4    | Bellstrike | Momentum, Crit            |

  @R-RET-05b @R-RET-05c @R-RET-05d
  Scenario: Disco F before step 38 could only roll Max Phys with Silkbind
    Given a Disc with lines "Max Phys, Power, Max Silkbind, Crit, Agility"
    And it was retuned on line 3
    And "Min Phys" was recorded as already retuned out
    When line 3 is retuned with Silkbind
    Then every outcome the game showed is offered: "Max Phys"
    And every other outcome offered is flagged

  @R-RET-05d
  Scenario: Colgante · H, if it were not relayed, would flag Power and Max Phys on line 5
    Given the sample sheet piece "Colgante · H" as if it were not relayed
    Then line 5 offers "Power" flagged "already in lines 2–5" (likely)
    And line 5 offers "Max Phys" flagged "already in lines 2–5" (likely)
