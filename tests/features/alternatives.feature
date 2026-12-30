Feature: Alternatives
  Each profile gets its non-dominated alternatives: no other option is equal or better on every
  dimension (guaranteed and possible changes, pieces moved, godstats lost, Crit/Precision short,
  changes added to other profiles, flagged retunes) and better on one. The guide is never
  relaxed: an option short of a capped line or a godstat is listed, labeled, and the player
  decides.

  Background:
    Given seven relayed pieces that match the guide, and a Disc slot

  @R-VER-04 @R-VER-01
  Scenario: Retuning the equipped piece and equipping a spare one are both shown
    Given the equipped Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Min Phys" that can still retune line 5
    And a spare relayed Disc "Disc B" with lines "Max Phys, Power, Crit, Agility, Momentum"
    And the guide asks for the Disc lines "Max Phys, Power, Crit, Agility, Momentum"
    When the profile is verified
    Then it shows 2 alternatives
    And the alternative with "Disc A" scores possible 0, guaranteed 1, moved 0
    And the alternative with "Disc B" scores possible 0, guaranteed 0, moved 1

  @R-VER-05 @R-PROF-02 @R-PROF-03
  Scenario Outline: An option short of a capped line or a godstat is listed and labeled
    Given the equipped relayed Disc "Disc A" with lines "<equipped lines>"
    And a spare relayed Disc "Disc B" with lines "<spare lines>"
    And the guide asks for the Disc lines "<guide lines>"
    When the profile is verified
    Then it shows 2 alternatives
    And the alternative with "Disc B" is labeled "<label>"
    And the alternative with "Disc A" has no label

    Examples:
      | equipped lines                               | spare lines                                     | guide lines                                       | label                         |
      | Max Phys, Power, Crit, Agility, Min Phys     | Max Phys, Power, Momentum, Agility, Affinity    | Max Phys, Power, Crit, Momentum, Affinity         | Crit short by 1               |
      | Max Phys, Power, Precision, Agility, Min Phys | Max Phys, Power, Momentum, Agility, Affinity   | Max Phys, Power, Precision, Momentum, Affinity    | Precision short by 1          |
      | Max Phys, Crit, Power, Min Phys, DMG vs Boss | Max Phys, Crit, Momentum, Agility, Power        | Max Phys, Crit, Momentum, Agility, DMG vs Boss    | loses 1 DMG vs Boss (godstat) |

  @R-VER-05 @R-PATH-01
  Scenario: Only capped lines and godstats are labeled: an option short of a path Max is not
    Given the equipped relayed Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Momentum"
    And a spare relayed Disc "Disc B" with lines "Max Phys, Power, Crit, Agility, Max Stonesplit"
    And the guide asks for the Disc lines "Max Phys, Power, Crit, Agility, Max Stonesplit"
    When the profile is verified
    Then it shows 2 alternatives
    And the alternative with "Disc A" misses "1 Max Stonesplit" and has "1 Momentum" extra
    And the alternative with "Disc A" has no label

  @R-VER-05 @R-PROF-02
  Scenario: Adopting godstats is the player's choice: one the guide does not ask for is an extra line
    Given the equipped relayed Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, DMG vs Boss"
    And a spare relayed Disc "Disc B" with lines "Max Phys, Power, Crit, Agility, Momentum"
    And the guide asks for the Disc lines "Max Phys, Power, Crit, Agility, Momentum"
    When the profile is verified
    Then it shows 2 alternatives
    And the alternative with "Disc A" misses "1 Momentum" and has "1 DMG vs Boss" extra
    And the alternative with "Disc A" has no label
    And the alternative with "Disc B" scores possible 0, guaranteed 0, moved 1

  @R-VER-05
  Scenario: The guide is never relaxed: every deviation appears in missing and extra
    Given the equipped relayed Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Min Phys"
    And the guide asks for the Disc lines "Max Phys, Power, Crit, Agility, Momentum"
    When the profile is verified
    Then it shows 1 alternative
    And the alternative with "Disc A" misses "1 Momentum" and has "1 Min Phys" extra

  @R-VER-01
  Scenario: A single option is the best on every dimension
    Given the equipped relayed Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Momentum"
    And the guide asks for the Disc lines "Max Phys, Power, Crit, Agility, Momentum"
    When the profile is verified
    Then it shows 1 alternative
    And the alternative with "Disc A" is the best on every dimension

  @R-VER-01
  Scenario: Options with exactly the same values are shown once, with how many more there are
    Given the equipped relayed Disc "Disc A" with lines "Max Phys, Power, Crit, Agility, Min Phys"
    And a spare relayed Disc "Disc B" with lines "Max Phys, Power, Crit, Agility, Momentum"
    And a spare relayed Disc "Disc C" with lines "Max Phys, Power, Crit, Agility, Momentum"
    And the guide asks for the Disc lines "Max Phys, Power, Crit, Agility, Momentum"
    When the profile is verified
    Then it shows 2 alternatives
    And the alternative that equips a spare Disc has 1 option with the same values
