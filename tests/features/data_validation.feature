Feature: Data validation
  Bad data stops the verification with a message that says what to fix. The optimizer never
  makes up a result from a sheet it cannot trust.

  Background:
    Given a profile "P" that equips eight relayed pieces matching its guide

  @R-VER-01a
  Scenario Outline: A guide must add up to 40 lines
    Given the guide of "P" asks for <delta> Power
    When the builds are verified
    Then the verification stops with "The guide for P adds up to <total> lines (must be 40)"

    Examples:
      | delta     | total |
      | 1 less    | 39    |
      | 1 more    | 41    |

  @R-VER-01a
  Scenario Outline: A guide may only have known rows and no negative values
    Given the guide of "P" asks for <count> "<row>" instead of <count> Power
    When the builds are verified
    Then the verification stops with "<message>"

    Examples:
      | row        | count | message                                        |
      | Powr       | 1     | The guide for P has unknown rows: ['Powr']     |
      | Vs. Player | -1    | The guide for P has negative values            |

  @R-VER-01
  Scenario: A guide may ask for 0 of a line
    Given the guide of "P" asks for 0 "Art of Drum" instead of 0 Power
    When the builds are verified without errors
    Then "P" has 0 changes today

  @R-VER-01a
  Scenario: A misspelled line on a piece is named
    Given the piece "Fan" has line 2 written "Powr"
    When the builds are verified
    Then the verification stops with "Fan: unknown line ['Powr'] (typo?)"

  @R-VER-01a
  Scenario: A misspelled outcome recorded as retuned out is named
    Given the piece "Bracer" has "Powr" recorded as retuned out
    When the builds are verified
    Then the verification stops with "Bracer: unknown line ['Powr'] recorded as retuned out (typo?)"

  @R-VER-01a
  Scenario Outline: A profile equips 8 pieces, one per slot, 2 of them weapons
    Given <change>
    When the builds are verified
    Then the verification stops with "<message>"

    Examples:
      | change                                                   | message                                                               |
      | "P" does not equip "Bracer"                              | P has 7 equipped pieces in 7 slots (must be 8 pieces, one per slot)   |
      | "P" also equips a spare "Bracer" named "Bracer B"        | P has 9 equipped pieces in 8 slots (must be 8 pieces, one per slot)   |
      | "P" equips a spare "Bracer" named "Bracer B" instead of "Fan" | P has 8 equipped pieces in 7 slots (must be 8 pieces, one per slot) |
      | "P" equips a spare "Drum" named "Drum B" instead of "Disc" | P must have exactly 2 weapons equipped                              |

  @R-VER-01a
  Scenario: An equipped piece must be in the inventory
    Given "P" equips "Bracer Z" instead of "Bracer"
    When the builds are verified
    Then the verification stops with "P has equipped pieces that are not in the inventory: ['Bracer Z']"

  @R-VER-01a
  Scenario: There must be at least one profile
    Given no profiles
    When the builds are verified
    Then the verification stops with "There are no profiles"

  @R-VER-01a
  Scenario Outline: A piece has 5 lines, a known slot and its R line on 2 to 5
    When a piece "X" is entered in slot "<slot>" with <count> lines and R line <r line>
    Then the verification stops with "<message>"

    Examples:
      | slot | count | r line | message                                                    |
      | Disc | 4     | none   | X: has 4 lines (must have 5)                               |
      | Disc | 6     | none   | X: has 6 lines (must have 5)                               |
      | Ring | 5     | none   | X: unknown slot 'Ring' (valid slots: Bracer, Chest, Disc, Drum, Dual Blades, Dual Spears, Fan, Gauntlets, Greaves, Helm, Heng Blade, Mo Blade, Pendant, Rope Dart, Spear, Sword, Umbrella) |
      | Disc | 5     | 1      | X: invalid R line 1 (must be 2 to 5; line 1 is never retuned) |
      | Disc | 5     | 6      | X: invalid R line 6 (must be 2 to 5; line 1 is never retuned) |

  # --- The catalog: which weapons and godstats exist ----------------------------------------

  @R-VER-01 @R-PROF-02
  Scenario: The template's weapons and godstats load like any other: a Sword with Art of Sword DMG Boost
    Given "P" equips a Sword with "Art of Sword DMG Boost" on line 5 instead of the Fan
    When the builds are verified without errors
    Then "P" has 0 changes today

  @R-VER-01 @R-PROF-02
  Scenario: A weapon and a godstat added to the catalog load like any other
    Given the catalog also lists the weapon "Halberd" and the godstat "Art of Halberd DMG Boost"
    And "P" equips a Halberd with "Art of Halberd DMG Boost" on line 5 instead of the Fan
    When the builds are verified without errors
    Then "P" has 0 changes today

  @R-VER-01a
  Scenario Outline: A weapon or a godstat the catalog does not list stops the verification
    Given "P" equips a Halberd with "Art of Halberd DMG Boost" on line 5 instead of the Fan
    And the catalog <lists>
    When the builds are verified
    Then the verification stops with "<message>"

    Examples:
      | lists                                    | message                                                                                                                  |
      | lists only the template's weapons and godstats | Halberd: unknown slot 'Halberd' (valid slots: Bracer, Chest, Disc, Drum, Dual Blades, Dual Spears, Fan, Gauntlets, Greaves, Helm, Heng Blade, Mo Blade, Pendant, Rope Dart, Spear, Sword, Umbrella) |
      | also lists the weapon "Halberd"          | The guide for P has unknown rows: ['Art of Halberd DMG Boost']                                                           |

  @R-VER-01a
  Scenario Outline: A catalog cannot list an armor slot as a weapon or a base line as a godstat
    When a catalog lists the weapon "<weapon>" and the godstat "<godstat>"
    Then the verification stops with "<message>"

    Examples:
      | weapon | godstat                       | message                                                                     |
      | Helm   | Art of Sword DMG Boost        | The catalog lists armor slots as weapons: ['Helm']                          |
      | Sword  | Crit                          | The catalog lists base lines as godstats: ['Crit']                          |
      | Sword  | Max Formless                  | The catalog lists base lines as godstats: ['Max Formless']                  |

  # --- The path the build selected ------------------------------------------------------------

  @R-PATH-01 @R-VER-01a
  Scenario Outline: A build whose path matters and is not said stops, and asks for it
    Given <build>
    When the builds are verified
    Then the verification stops with "<message>"

    Examples:
      | build | message |
      | "P" has no path and its guide asks for 1 "Max Silkbind" instead of 1 Power | P has no Path and its guide asks for Max Silkbind: ask the player which path the build uses (Bellstrike, Silkbind, Bamboocut or Stonesplit) and write it in the Path column of the Summary tab (a sheet without it needs --resize) |
      | "P" has no path and its "Fan" has "Min Formless" on line 5 | P has no Path and it equips Formless lines (Fan): ask the player which path the build uses (Bellstrike, Silkbind, Bamboocut or Stonesplit) and write it in the Path column of the Summary tab (a sheet without it needs --resize) |
      | "P" selected the path "Formless" | P: unknown path 'Formless' (must be Bellstrike, Silkbind, Bamboocut or Stonesplit) |

  @R-PATH-01
  Scenario: A build with no path lines and no Formless does not need its path
    When the builds are verified without errors
    Then "P" has 0 changes today
