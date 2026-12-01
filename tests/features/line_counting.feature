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
