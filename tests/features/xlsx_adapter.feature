Feature: Reading the exported sheet
  The sheet is in Spanish: its tab, header and slot names are mapped to the optimizer's names
  only here. A sheet the reader cannot trust stops with a message that says what to fix.

  Background:
    Given the sample sheet

  @R-VER-01
  Scenario Outline: Spanish slot names map to the game's slots
    When the sheet is read
    Then the piece "<piece>" is in the slot <slot>

    Examples:
      | piece     | slot  |
      | Lanza · T | Spear |
      | Disco · H | Disc  |

  @R-VER-01
  Scenario Outline: Older sheets name two weapon slots differently
    Given the Slot of "<piece>" says "<older name>"
    When the sheet is read
    Then the piece "<piece>" is in the slot <slot>

    Examples:
      | piece         | older name  | slot     |
      | Mo Blade · T  | Espada      | Mo Blade |
      | Lanza · T     | Lanza larga | Spear    |

  @R-VER-01
  Scenario: Profiles are read in the Resumen order, which is the priority
    When the sheet is read
    Then the profiles are "Jade PvE, Jade PvP, Healer PvP, Healer PvE, Tanque PvE, Wings PvE, Tanque PvP, Wings PvP"

  @R-VER-01
  Scenario Outline: The Resumen header is "Perfil", alone or followed by a note
    Given the Resumen cell A<row> says "<text>"
    When the sheet is read
    Then the first profile is "Jade PvE"

    Examples:
      | row | text                           |
      | 3   | Perfil (en orden de prioridad) |
      | 1   | Perfiles de la hoja            |

  @R-VER-01a
  Scenario Outline: A sheet the reader cannot trust stops with what to fix
    Given <damage>
    When the sheet is read
    Then the reading stops with "<message>"

    Examples:
      | damage                                         | message                                                            |
      | the sheet has no Guías tab                     | The sheet has no Guías tab                                         |
      | the Inventario header "Línea R" says "Linea R" | The Inventario tab is missing columns: ['Línea R']                 |
      | the Inventario row 3 has the piece of row 2    | Duplicate piece in the Inventario tab: Abanico K                 |
      | the Resumen cell A3 says "Perfiles"            | Could not find the header row starting with 'Perfil' in the Resumen tab |
      | the Resumen "Sobra" of "Jade PvE" says "Agility" | Cannot read 'Agility' in the Resumen tab (expected a count and a line, e.g. '2 Power') |

  @R-VER-01a
  Scenario Outline: A file that is not the exported sheet stops with what to fix
    Given <file>
    When the sheet is read
    Then the reading stops with a message that starts with "<start>"

    Examples:
      | file                       | start            |
      | a path where no file is    | File not found:  |
      | a text file named notes.md | Cannot open      |

  @R-VER-01a
  Scenario: The blank template is read up to its first profile with no guide
    Given the blank template
    When the sheet is read
    Then the reading stops with "Could not find the guide for Build 1 PvE in the Guías tab"

  @R-PROF-01
  Scenario: A PvP guide with no saved value is the PvE guide with Vs. Player instead of DMG vs Boss
    When the sheet is read
    Then the guide of "Jade PvP" has 2 "Vs. Player" and no "DMG vs Boss"
    And every guide adds up to 40 lines

  @R-RET-05c @R-VER-04
  Scenario Outline: "Excluidas en R" is optional; "?" marks an incomplete history
    Given the "Excluidas en R" of "Lanza · T" <cell>
    When the sheet is read
    Then "Lanza · T" has "<recorded>" recorded as retuned out and its history is <history>

    Examples:
      | cell                     | recorded        | history  |
      | is a column the sheet lacks | none        | unknown  |
      | is empty                 | none            | known    |
      | says "Min Phys, Power"   | Min Phys, Power | known    |
      | says "?"                 | none            | unknown  |
      | says "?, Power"          | Power           | unknown  |

  @R-RELAY-01 @R-RELAY-02
  Scenario Outline: Only "Sí" in the Relay column freezes a piece
    Given the Relay of "Lanza · T" says "<relay>"
    When the sheet is read
    Then "Lanza · T" is <frozen>

    Examples:
      | relay     | frozen     |
      | Sí        | relayed    |
      | No        | not relayed |
      | De origen | not relayed |

  @R-VER-01 @R-VER-01a
  Scenario Outline: The command line prints the report, or one error line, on any console
    Given <input>
    When the command line runs on a console that is not UTF-8
    Then it exits with <code> and its <stream> has the line "<line>"

    Examples:
      | input                                       | code | stream | line                                                   |
      | the sample sheet                            | 0    | output | ## 1. Jade PvE: today 1 → possible 1 · guaranteed 1   |
      | the Inventario row 3 has the piece of row 2 | 1    | errors | Error: Duplicate piece in the Inventario tab: Abanico K |
      | the sheet has no Guías tab                  | 1    | errors | Error: The sheet has no Guías tab                     |
      | no file argument                            | 2    | errors | Usage: python -m wwm_planner <sheet.xlsx>             |
