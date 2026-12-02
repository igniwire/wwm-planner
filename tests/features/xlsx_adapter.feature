Feature: Reading the exported sheet
  The sheet comes in Spanish or English (one template each): its tab, header and slot names are
  mapped to the optimizer's names only here. A sheet the reader cannot trust stops with a message
  that says what to fix.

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
      | 1   | Perfil de cada build           |

  @R-VER-01
  Scenario Outline: The Summary header is "Profile", alone or followed by a note
    Given the sample sheet in English
    And the Summary cell A<row> says "<text>"
    When the sheet is read
    Then the first profile is "Jade PvE"

    Examples:
      | row | text                                                                           |
      | 3   | Profile (in priority order)                                                    |
      | 1   | Profile summary (all computed: do not type here, except the names in column A) |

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
      | the Línea R of "Abanico K" says "3a"           | Abanico K: Línea R says '3a' (must be a line number from 2 to 5, or empty) |
      | the Línea R of "Abanico K" says "?"            | Abanico K: Línea R says '?' (must be a line number from 2 to 5, or empty) |

  @R-VER-01a
  Scenario Outline: An empty row between profiles in the Resumen stops the reading instead of hiding the profiles below it
    Given the Resumen cell A<row> is empty
    When the sheet is read
    Then the reading stops with "<message>"

    Examples:
      | row | message |
      | 6   | The Guías tab has a column for Tanque PvE, Healer PvE, Wings PvE, Healer PvP, which are not profiles in the Resumen tab (is there an empty row between the profiles, or a column left for a profile you removed?) |
      | 10  | The Inventario tab has a column for Tanque PvP, Wings PvP, which are not profiles in the Resumen tab (is there an empty row between the profiles, or a column left for a profile you removed?) |
      | 11  | The Inventario tab has a column for Wings PvP, which is not a profile in the Resumen tab (is there an empty row between the profiles, or a column left for a profile you removed?) |

  @R-VER-01
  Scenario: Fewer profiles: a profile removed from the Resumen, the Guías and the Inventario is not read
    Given the profile "Wings PvP" is removed from the Resumen, the Guías and the Inventario
    When the sheet is read
    Then the profiles are "Jade PvE, Jade PvP, Healer PvP, Healer PvE, Tanque PvE, Wings PvE, Tanque PvP"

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

  @R-PROF-01
  Scenario Outline: The reader records which PvP guides it derived, so the player can confirm them
    When the sheet is read
    Then the guide of "<profile>" is <source>

    Examples:
      | profile    | source                     |
      | Jade PvP   | derived from "Jade PvE"    |
      | Wings PvP  | derived from "Wings PvE"   |
      | Healer PvP | written in the sheet       |
      | Jade PvE   | written in the sheet       |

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

  @R-VER-01
  Scenario Outline: A profile box counts as checked when it says yes in either language
    Given the sample sheet in English
    And the Jade PvE box of "Bracer A" says "<value>"
    When the sheet is read
    Then Jade PvE <equips> "Bracer A"

    Examples:
      | value | equips          |
      | Yes   | equips          |
      | Sí    | equips          |
      | x     | equips          |
      | No    | does not equip  |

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
      | no file argument                            | 2    | errors | Usage: python -m wwm_planner <sheet.xlsx>, or --check to test the optimizer |

  @R-VER-01
  Scenario: The English sheet reads the same as the Spanish one
    Given the sample sheet in English
    When the sheet is read
    Then it reads the same inventory and summary as the Spanish sample sheet

  @R-RELAY-01 @R-RELAY-02
  Scenario Outline: Only "Yes" in the Relay column of the English sheet freezes a piece
    Given the sample sheet in English
    And the Relay of "Lanza · T" says "<relay>"
    When the sheet is read
    Then "Lanza · T" is <frozen>

    Examples:
      | relay  | frozen      |
      | Yes    | relayed     |
      | No     | not relayed |
      | Origin | not relayed |

  Scenario Outline: An English sheet the reader cannot trust stops with what to fix
    Given the sample sheet in English
    And <problem>
    When the sheet is read
    Then the reading stops with "<message>"

    Examples:
      | problem                                      | message                                                                  |
      | the sheet has no Guides tab                  | The sheet has no Guides tab                                              |
      | the Inventory header "Line R" says "Line 6"  | The Inventory tab is missing columns: ['Line R']                         |
      | the Summary cell A3 says "Profiles"          | Could not find the header row starting with 'Profile' in the Summary tab |
      | the sheet has no Summary tab                 | The sheet has no Resumen or Summary tab                                  |

  Scenario: The English blank template is read up to its first profile with no guide
    Given the English blank template
    When the sheet is read
    Then the reading stops with "Could not find the guide for Build 1 PvE in the Guides tab"