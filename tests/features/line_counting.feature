Feature: Line counting
  A build is compared with its guide by the total of each line type over its 40 lines.
  One change is one extra line of one type plus one missing line of another.

  @R-COUNT-01
  Scenario: A build that matches its guide has 0 changes
    Given a build whose 8 pieces match its guide
    When the build is verified
    Then it needs 0 changes today

  @R-COUNT-02
  Scenario: One extra line and one missing line are 1 change
    Given a build whose 8 pieces match its guide
    And the guide asks for 1 Momentum instead of 1 Min Phys
    When the build is verified
    Then it needs 1 change today

  @R-COUNT-03
  Scenario: Only the totals count: the same lines in other places, or on other pieces, are 0 changes
    Given a build whose 8 pieces match its guide
    And every line moves to the next place, from piece to piece
    When the build is verified
    Then it needs 0 changes today

  # --- Formless: the Max or Min of the path the player selected -------------------------------

  @R-PATH-01
  Scenario Outline: A Formless line counts as the Max or Min of the path the build selected
    Given a <path> build whose guide asks for 1 "<asked>" and whose Fan has "<has>" there
    When the build is verified
    Then it needs <count> changes today

    Examples:
      | path       | asked          | has          | count |
      | Bellstrike | Max Bellstrike | Max Formless | 0     |
      | Silkbind   | Max Silkbind   | Max Formless | 0     |
      | Bamboocut  | Max Bamboocut  | Max Formless | 0     |
      | Stonesplit | Max Stonesplit | Max Formless | 0     |
      | Bellstrike | Min Bellstrike | Min Formless | 0     |
      | Silkbind   | Min Silkbind   | Min Formless | 0     |
      | Bamboocut  | Min Bamboocut  | Min Formless | 0     |
      | Stonesplit | Min Stonesplit | Min Formless | 0     |
      | Silkbind   | Max Silkbind   | Min Formless | 1     |
      | Silkbind   | Min Silkbind   | Max Formless | 1     |
      | Silkbind   | Max Stonesplit | Max Formless | 1     |

  @R-PATH-01 @R-WORK-02
  Scenario: The same Formless piece counts as a different path in each build that shares it
    Given a Silkbind build and a Stonesplit build that share a Fan with "Max Formless", each asking for its own path's Max
    When both builds are verified
    Then each needs 0 changes today

  @R-PATH-03
  Scenario: A line from another path is not the build's own
    Given a Silkbind build whose guide asks for 1 "Max Silkbind" and whose Fan has "Max Stonesplit" there
    When the build is verified
    Then it needs 1 changes today

  @R-PATH-01 @R-RET-04
  Scenario: A Silkbind build that lacks a Max Silkbind can retune a weapon to Max Formless
    Given a Silkbind build whose guide asks for 1 "Max Silkbind" and whose Fan has "Momentum" there
    And the Fan can still be retuned
    When the build is verified
    Then an alternative retunes the Fan to "Max Formless" and needs 0 changes

  @R-PATH-01 @R-WORK-02
  Scenario: Retuning a shared weapon to Max Formless improves two builds of different paths
    Given a Silkbind build and a Stonesplit build that share a Fan with "Momentum", each asking for its own path's Max
    And the shared Fan can still be retuned
    When both builds are verified
    Then retuning the Fan to "Max Formless" for the Silkbind build takes the Stonesplit build from 1 to 0 changes

  @R-PATH-01 @R-WORK-02
  Scenario: Retuning away a shared Formless line makes worse the build whose path it counts for
    Given a Silkbind build that asks for "Momentum" and a Stonesplit build that asks for "Max Stonesplit" on a shared Fan with "Max Formless"
    And the shared Fan can still be retuned
    When both builds are verified
    Then retuning the Fan to "Momentum" for the Silkbind build takes the Stonesplit build from 0 to 1 changes
