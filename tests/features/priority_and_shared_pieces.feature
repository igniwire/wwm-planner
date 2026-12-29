Feature: Priority and shared pieces
  A piece has one configuration in the game, so a retune affects every profile that uses it.
  Every profile is solved with the whole inventory: no piece is locked by another profile.
  Priority is information for the player; each retune states how it changes the other
  profiles, and pieces the A alternatives configure differently are listed as conflicts.

  Background:
    Given two builds that share every piece, a Disc that can still retune line 5
    And "Damage" wants Momentum on the Disc instead of Min Phys

  @R-VER-02 @R-WORK-02
  Scenario: A retune is proposed even when a higher-priority profile wants the piece as it is
    Given "Support" wants the Disc as it is
    And the priority is "Support, Damage"
    When the builds are verified
    Then an alternative of "Damage" retunes the Disc line 5 to Momentum and needs 0 possible changes
    And "Support" keeps the Disc as it is and needs 0 possible changes

  @R-VER-02
  Scenario Outline: A retune states its effect on every other profile that uses the piece
    Given "Support" wants <support wants> on the Disc
    And the priority is "Damage, Support"
    When the builds are verified
    Then the report says "<effect>" under the Disc retune

    Examples:
      | support wants | effect                         |
      | Min Phys      | makes 2. Support worse (0 → 1) |
      | Momentum      | also improves 2. Support (1 → 0) |

  @R-WORK-02
  Scenario: A piece the A alternatives configure differently is a conflict for the player
    Given "Support" wants Affinity on the Disc
    And the priority is "Damage, Support"
    When the builds are verified
    Then the report lists the conflict "Disc: 1. Damage wants line 5 Min Phys → Momentum · 2. Support wants line 5 Min Phys → Affinity"

  @R-VER-02
  Scenario: The priority order does not change any proposal
    Given "Support" wants the Disc as it is
    When the builds are verified in the order "Damage, Support" and in the order "Support, Damage"
    Then every profile gets the same proposal both times

  @R-VER-02
  Scenario: A build on hold gets no retunes of its own
    Given "Support" wants the Disc as it is
    And "Damage" is on hold
    And the priority is "Damage, Support"
    When the builds are verified
    Then no alternative of "Damage" retunes and the best needs 1 possible change
    And the report header of "Damage" ends with "on hold: no retunes proposed"
    And the report header of "Support" does not mention a hold
