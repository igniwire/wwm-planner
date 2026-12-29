Feature: Self-check
  Before the first verification of a conversation, Claude runs "python -m wwm_planner --check".
  It solves a small inventory whose answer is known, so a missing library or a solver that gives
  a different answer shows up before any player data is involved.

  @R-FIRST-00
  Scenario: The optimizer solves the known inventory and says which versions it runs with
    When the self-check runs
    Then it exits with 0 and says "Optimizer ready: wwm-planner "

  @R-FIRST-00
  Scenario Outline: A missing library is named, without a traceback
    Given the Python library <library> is missing
    When the command line runs with "<argument>"
    Then it exits with 3 and its errors say "Error: missing Python library: <library>"

    Examples:
      | library  | argument    |
      | scipy    | --check     |
      | numpy    | --check     |
      | openpyxl | --check     |
      | openpyxl | sample sheet |

  @R-FIRST-00
  Scenario: A solver that does not give the known answer stops the check
    Given the self-check expects 2 changes today
    When the self-check runs
    Then it exits with 3 and its errors say "Error: the self-check found 1 changes today"

  @R-VER-01a
  Scenario Outline: A solver that gives up is an error, not "there are no more options"
    Given the solver gives up on its search number <number>
    When the command line runs with "<argument>"
    Then it exits with 3 and its errors say "Error: the solver stopped without an answer (numerical difficulties)"

    Examples:
      | number | argument     |
      | 1      | --check      |
      | 2      | --check      |
      | 2      | sample sheet |
