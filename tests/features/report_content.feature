Feature: Report content
  The report is what Claude reads and explains to the player. Every retune names its libraries
  and odds, every outcome that may not roll says to confirm it in the in-game preview, every
  piece that moves is named, and every deviation from the guide is labeled.

  Background:
    Given seven relayed pieces that match the guide, and a Disc slot

  @R-VER-04
  Scenario: The header gives today's changes, the best possible and the best guaranteed
    Given the equipped Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Min Phys" that can still retune line 5
    And the guide asks for the Disc lines "Max Phys, Power, Crit, Agility, Momentum"
    When the report is written
    Then the report has the line "## 1. P: today 1 → possible 0 · guaranteed 1"
    And the report says nothing about a derived guide

  @R-PROF-01
  Scenario: A PvP guide the reader derived is pointed out under the profile's header
    Given the equipped relayed Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Momentum"
    And the guide asks for the Disc lines "Max Phys, Power, Crit, Agility, Momentum"
    And the guide of "P" was derived from "P PvE"
    When the report is written
    Then the report has the line "guide derived from P PvE (Vs. Player instead of DMG vs Boss): write the PvP column to change it"

  @R-RET-06 @R-RET-07
  Scenario: Every retune names each library with its odds
    Given the equipped Disc "Disc A" with lines "Max Phys, Momentum, Crit, Agility, Min Phys" that can still retune line 5
    And the guide asks for the Disc lines "Max Phys, Momentum, Crit, Agility, Power"
    When the report is written
    Then the report has the line "retune Disc A: line 5 Min Phys → Power [Silkbind 1 in 3–5 · Bamboocut 1 in 3–5 · Stonesplit 1 in 3–5 · Bellstrike 1 in 4–6]"

  @R-RET-07 @R-VER-04
  Scenario Outline: An outcome that may not roll says to confirm it in the in-game preview
    Given <disc>
    And the guide asks for the Disc lines "<guide lines>"
    When the report is written
    Then the report has the line "confirm in the in-game preview: <reason>"

    Examples:
      | disc                                                                                                                   | guide lines                                   | reason                              |
      | the equipped Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Min Phys" that can still retune line 5, with an incomplete history | Max Phys, Power, Crit, Agility, Momentum | R-line history incomplete (uncertain) |
      | the equipped Disc "Disc A" with lines "Max Phys, Power, Crit, Momentum, Min Phys" that can still retune line 5           | Max Phys, Power, Crit, Momentum, Momentum     | already in lines 2–5 (likely)       |

  @R-VER-01
  Scenario: A swap names the piece that enters and the one that leaves
    Given the equipped relayed Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Min Phys"
    And a spare relayed Disc "Disc B" with lines "Max Phys, Power, Crit, Agility, Momentum"
    And the guide asks for the Disc lines "Max Phys, Power, Crit, Agility, Momentum"
    When the report is written
    Then the report has the line "equip Disc B instead of Disc A"

  @R-VER-05
  Scenario: Counts are sorted like the sheet's Resumen tab: most first, then by name
    Given the equipped relayed Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Min Phys"
    And the guide asks for the Disc lines "Max Phys, Affinity, Crit, Momentum, Momentum"
    When the report is written
    Then the report has the line "missing 2 Momentum, 1 Affinity · extra 1 Agility, 1 Min Phys, 1 Power"

  @R-VER-05
  Scenario Outline: Every deviation from the guide is labeled
    Given the equipped relayed Disc "Disc A" with lines "<equipped lines>"
    And the guide asks for the Disc lines "<guide lines>"
    When the report is written
    Then the report has the line "<label>"

    Examples:
      | equipped lines                               | guide lines                                    | label                         |
      | Max Phys, Power, Agility, Momentum, Min Phys | Max Phys, Power, Crit, Agility, Momentum       | Crit short by 1               |
      | Max Phys, Crit, Power, Min Phys, Agility     | Max Phys, Crit, Power, Agility, DMG vs Boss    | loses 1 DMG vs Boss (godstat) |
