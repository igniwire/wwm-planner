Feature: Reading the exported sheet
  The sheet is the English template, which Claude fills from whatever the player brings: its tab,
  header and slot names are mapped to the optimizer's names only here. A sheet the reader cannot
  trust stops with a message that says what to fix.

  Background:
    Given the sample sheet

  @R-VER-01
  Scenario Outline: Slot names are the game's slots
    When the sheet is read
    Then the piece "<piece>" is in the slot <slot>

    Examples:
      | piece     | slot  |
      | Lanza · T | Spear |
      | Disco · H | Disc  |

  @R-VER-01
  Scenario: Profiles are read in the Summary order, which is the priority
    When the sheet is read
    Then the profiles are "Jade PvE, Jade PvP, Healer PvP, Healer PvE, Tanque PvE, Wings PvE, Tanque PvP, Wings PvP"

  @R-VER-01
  Scenario Outline: The Summary header is "Profile", alone or followed by a note
    Given the Summary cell A<row> says "<text>"
    When the sheet is read
    Then the first profile is "Jade PvE"

    Examples:
      | row | text                                                                           |
      | 3   | Profile (in priority order)                                                    |
      | 1   | Profile summary (all computed: do not type here, except the names in column A) |
      | 1   | Profile summary (all computed: do not type here, except the names in column A and On hold) |
      | 1   | Profiles of the sheet                                                          |

  @R-VER-01a
  Scenario Outline: A sheet the reader cannot trust stops with what to fix
    Given <damage>
    When the sheet is read
    Then the reading stops with "<message>"

    Examples:
      | damage                                           | message                                                                  |
      | the sheet has no Summary tab                     | The sheet has no Summary tab                                             |
      | the sheet has no Guides tab                      | The sheet has no Guides tab                                              |
      | the Inventory header "Line R" says "Line 6"      | The Inventory tab is missing columns: ['Line R']                         |
      | the Inventory row 3 has the piece of row 2       | Duplicate piece in the Inventory tab: Abanico K                          |
      | the Summary cell A5 says "Jade PvE"              | Duplicate profile in the Summary tab: Jade PvE                           |
      | the Summary cell A4 is empty                     | The Summary tab has no profiles                                          |
      | the Summary cell A3 says "Profiles"              | Could not find the header row starting with 'Profile' in the Summary tab |
      | the Summary "Extra" of "Jade PvE" says "Agility" | Cannot read 'Agility' in the Summary tab (expected a count and a line, e.g. '2 Power') |
      | the Line R of "Abanico K" says "3a"              | Abanico K: Line R says '3a' (must be a line number from 2 to 5, or empty) |
      | the Line R of "Abanico K" says "?"               | Abanico K: Line R says '?' (must be a line number from 2 to 5, or empty) |

  @R-VER-01a
  Scenario: The old Spanish sheet stops with what to do, instead of a missing tab
    Given the sheet is the old Spanish sheet, with a Resumen tab
    When the sheet is read
    Then the reading stops with "This is the old Spanish sheet (it has a Resumen tab): the optimizer reads only the English template. Copy the data into template/wwm-planner-sheet.xlsx first, then check it"

  @R-VER-01a
  Scenario: A sheet saved without the values of its formulas says to recalculate it, not that a guide is missing
    Given the sample sheet filled into the template and saved without recalculating it
    When the sheet is read
    Then the reading stops with "The Guides tab has no profile names in its header row: the sheet was saved without the values of its formulas. Recalculate it (LibreOffice, or open and save it in Excel) before reading it"

  @R-VER-01a
  Scenario: An empty Slot says it is empty, not "None"
    Given the Slot of "Lanza · T" is empty
    When the sheet is read
    Then the reading stops with a message that starts with "Lanza · T: unknown slot '' (valid slots: Bracer, Chest"

  @R-VER-01a
  Scenario: A slot the game does not have stops the reading, with the valid slots
    Given the Slot of "Lanza · T" says "Lanza"
    When the sheet is read
    Then the reading stops with a message that starts with "Lanza · T: unknown slot 'Lanza' (valid slots: Bracer, Chest"

  @R-VER-01a
  Scenario Outline: An empty row between profiles in the Summary stops the reading instead of hiding the profiles below it
    Given the Summary cell A<row> is empty
    When the sheet is read
    Then the reading stops with "<message>"

    Examples:
      | row | message |
      | 6   | The Guides tab has a column for Tanque PvE, Healer PvE, Wings PvE, Healer PvP, Tanque PvP, Wings PvP, which are not profiles in the Summary tab (is there an empty row between the profiles, or a column left for a profile you removed?) |
      | 10  | The Guides tab has a column for Tanque PvP, Wings PvP, which are not profiles in the Summary tab (is there an empty row between the profiles, or a column left for a profile you removed?) |
      | 11  | The Guides tab has a column for Wings PvP, which is not a profile in the Summary tab (is there an empty row between the profiles, or a column left for a profile you removed?) |

  @R-VER-01
  Scenario: Ticked boxes under a profile the Summary does not have stop the reading
    Given the Inventory has a column "Ghost PvE" with a ticked box for "Bracer A"
    When the sheet is read
    Then the reading stops with "The Inventory tab has a column for Ghost PvE, which is not a profile in the Summary tab (is there an empty row between the profiles, or a column left for a profile you removed?)"

  @R-VER-01
  Scenario: Fewer profiles: a profile removed from the Summary, the Guides and the Inventory is not read
    Given the profile "Wings PvP" is removed from the Summary, the Guides and the Inventory
    When the sheet is read
    Then the profiles are "Jade PvE, Jade PvP, Healer PvP, Healer PvE, Tanque PvE, Wings PvE, Tanque PvP"

  @R-VER-02
  Scenario Outline: Only "Yes" in the Summary column "On hold" puts a build on hold
    Given the On hold of "Wings PvP" <cell>
    When the sheet is read
    Then the builds on hold are "<builds>"

    Examples:
      | cell                        | builds    |
      | says "Yes"                  | Wings PvP |
      | says "No"                   | none      |
      | is empty                    | none      |
      | is a column the sheet lacks | none      |

  @R-VER-02 @R-VER-01a
  Scenario Outline: An On hold the dropdown does not offer stops the reading
    Given the On hold of "Wings PvP" says "<value>"
    When the sheet is read
    Then the reading stops with "Wings PvP: On hold says '<value>' (must be Yes or No, or empty)"

    Examples:
      | value |
      | yes   |
      | x     |

  @R-VER-01a
  Scenario Outline: A file that is not the exported sheet stops with what to fix
    Given <file>
    When the sheet is read
    Then the reading stops with a message that starts with "<start>"

    Examples:
      | file                                      | start            |
      | a path where no file is                   | File not found:  |
      | a text file named notes.md                | Cannot open      |
      | a zip of photos renamed to photos.xlsx    | Cannot open      |
      | a Word document renamed to notes.xlsx     | Cannot open      |

  @R-VER-01a
  Scenario: The blank template, never recalculated, says to recalculate it
    Given the blank template
    When the sheet is read
    Then the reading stops with "The Guides tab has no profile names in its header row: the sheet was saved without the values of its formulas. Recalculate it (LibreOffice, or open and save it in Excel) before reading it"

  @R-PROF-01
  Scenario: A PvP profile's guide is the one written in its column, like any other profile's
    When the sheet is read
    Then the guide of "Jade PvP" has 2 "Vs. Player" and no "DMG vs Boss"
    And every guide adds up to 40 lines

  @R-SHEET-01
  Scenario Outline: A guide count that is not a whole number stops the reading: it is never cut to one
    Given the guide of "Jade PvE" says <count> for "<line>"
    When the sheet is read
    Then the reading stops with "The guide for Jade PvE has <count> for <line> in the Guides tab (must be a whole number)"

    Examples:
      | count | line    |
      | 8.5   | Power   |
      | 0.5   | Agility |

  @R-PROF-01
  Scenario Outline: A profile with no guide stops the reading: no guide is taken from another profile
    Given the Guides column of "<profile>" is empty
    When the sheet is read
    Then the reading stops with "Could not find the guide for <profile> in the Guides tab"

    Examples:
      | profile   |
      | Jade PvP  |
      | Jade PvE  |

  @R-RET-05c @R-VER-04
  Scenario Outline: "Excluded in R" is optional; an R line has a known history only when the cell says so
    Given the "Excluded in R" of "Lanza · T" <cell>
    When the sheet is read
    Then "Lanza · T" has "<recorded>" recorded as retuned out and its history is <history>

    Examples:
      | cell                     | recorded        | history  |
      | is a column the sheet lacks | none        | unknown  |
      | is empty                 | none            | unknown  |
      | says "none"              | none            | known    |
      | says "Min Phys, Power"   | Min Phys, Power | known    |
      | says "?"                 | none            | unknown  |
      | says "?, Power"          | Power           | unknown  |

  @R-RET-05c @R-VER-04
  Scenario: A piece never retuned has a known history with an empty "Excluded in R"
    Given the "Excluded in R" of "Bracer K" is empty
    When the sheet is read
    Then "Bracer K" has "none" recorded as retuned out and its history is known

  @R-RET-05c @R-VER-01a
  Scenario Outline: "none" together with other values in "Excluded in R" stops the reading
    Given the "Excluded in R" of "Lanza · T" says "<cell>"
    When the sheet is read
    Then the reading stops with "Lanza · T: 'Excluded in R' says 'none' together with other values (write 'none' alone, or only the lines that already rolled)"

    Examples:
      | cell        |
      | none, Power |
      | ?, none     |

  @R-RELAY-01 @R-RELAY-02
  Scenario Outline: Only "Yes" in the Relay column freezes a piece
    Given the Relay of "Lanza · T" says "<relay>"
    When the sheet is read
    Then "Lanza · T" is <frozen>

    Examples:
      | relay  | frozen      |
      | Yes    | relayed     |
      | No     | not relayed |
      | Origin | not relayed |

  @R-RELAY-01 @R-VER-01a
  Scenario Outline: A Relay the dropdown does not offer stops the reading, so a relayed piece is never read as free to retune
    Given the Relay of "Lanza · T" <cell>
    When the sheet is read
    Then the reading stops with "Lanza · T: Relay says '<shown>' (must be Yes, No or Origin)"

    Examples:
      | cell                  | shown     |
      | says "Sí"             | Sí        |
      | says "De origen"      | De origen |
      | says "yes"            | yes       |
      | is empty              |           |

  @R-VER-01
  Scenario Outline: A profile box is a checkbox: only a ticked box equips the piece
    Given the Jade PvE box of "Bracer A" is <state>
    When the sheet is read
    Then Jade PvE <equips> "Bracer A"

    Examples:
      | state    | equips         |
      | ticked   | equips         |
      | unticked | does not equip |
      | empty    | does not equip |

  @R-VER-01a
  Scenario Outline: Text in a profile box stops the reading, because the sheet's formulas count only ticked boxes
    Given the Jade PvE box of "Bracer A" says "<value>"
    When the sheet is read
    Then the reading stops with "Bracer A: the Jade PvE box holds the text '<value>' (it must be a checkbox, ticked or unticked: typed text is not a tick, not even TRUE)"

    Examples:
      | value     |
      | Yes       |
      | x         |
      | TRUE      |
      | Sí        |
      | VERDADERO |

  @R-VER-01 @R-VER-01a
  Scenario Outline: The command line prints the report, or one error line, on any console
    Given <input>
    When the command line runs on a console that is not UTF-8
    Then it exits with <code> and its <stream> has the line "<line>"

    Examples:
      | input                                       | code | stream | line                                                   |
      | the sample sheet                            | 0    | output | ## 1. Jade PvE: today 1 → possible 1 · guaranteed 1   |
      | the Inventory row 3 has the piece of row 2  | 1    | errors | Error: Duplicate piece in the Inventory tab: Abanico K  |
      | the sheet has no Guides tab                 | 1    | errors | Error: The sheet has no Guides tab                    |
      | the Relay of "Abanico K" says "Yes → No"    | 1    | errors | Error: Abanico K: Relay says 'Yes → No' (must be Yes, No or Origin) |
      | no file argument                            | 2    | errors | Usage: python -m wwm_planner <sheet.xlsx>, or --check to test the optimizer, or --check <sheet.xlsx> to compare its version with the template, or --resize <sheet.xlsx> <new.xlsx> [--profiles N] to rebuild the sheet |

  @R-SHEET-02
  Scenario: The report starts with a notice when the sheet is older than the template
    Given the sheet has only the profile "Jade PvE"
    When the command line runs on a console that is not UTF-8
    Then its output starts with "Sheet with no version (made before 0.1.4): rebuild it with --resize to get the template's changes"

  @R-SHEET-02
  Scenario: A sheet of the current version gets no notice
    Given the sheet has only the profile "Jade PvE"
    And the sheet has the current version in Summary A2
    When the command line runs on a console that is not UTF-8
    Then its output starts with "## 1. Jade PvE: today 1"

  # --- The Catalog tab: the weapons and godstats the sheet knows -----------------------------

  @R-VER-01
  Scenario: A sheet made before the Catalog tab is read with the template's weapons and godstats
    When the sheet is read
    Then the sheet's catalog has the weapons "Drum, Dual Blades, Dual Spears, Fan, Gauntlets, Heng Blade, Mo Blade, Rope Dart, Spear, Sword, Umbrella"

  @R-VER-01 @R-PROF-02
  Scenario: A weapon and a godstat added to the Catalog tab are read like any other
    Given the sheet has the template's Catalog tab
    And the Catalog tab also lists the Slot "Halberd" as "Weapon"
    And the Catalog tab also lists the Line "Art of Halberd DMG Boost" as "Godstat"
    And the Slot of "Lanza · T" says "Halberd"
    When the sheet is read
    Then the piece "Lanza · T" is in the slot Halberd
    And the sheet's catalog has the godstat "Art of Halberd DMG Boost"

  @R-VER-01a
  Scenario: A slot the Catalog tab does not list stops the reading, with the slots it lists
    Given the sheet has the template's Catalog tab
    And the Catalog tab also lists the Slot "Halberd" as "Weapon"
    And the Slot of "Lanza · T" says "Glaive"
    When the sheet is read
    Then the reading stops with "Lanza · T: unknown slot 'Glaive' (valid slots: Bracer, Chest, Disc, Drum, Dual Blades, Dual Spears, Fan, Gauntlets, Greaves, Halberd, Helm, Heng Blade, Mo Blade, Pendant, Rope Dart, Spear, Sword, Umbrella)"

  @R-VER-01a
  Scenario Outline: A Catalog tab the reader cannot trust stops with what to fix
    Given the sheet has the template's Catalog tab
    And <change>
    When the sheet is read
    Then the reading stops with "<message>"

    Examples:
      | change                                                          | message                                                                                                   |
      | the Catalog tab also lists the Slot "Halberd" as "Wepon"        | The Catalog tab says Halberd is 'Wepon' (must be Armor or Weapon)                                         |
      | the Catalog tab also lists the Line "Art of Halberd DMG Boost" as "" | The Catalog tab says Art of Halberd DMG Boost is '' (must be Base or Godstat)                       |
      | the Catalog tab also lists the Slot "Fan" as "Weapon"           | The Catalog tab lists Fan twice                                                                           |
      | the Catalog tab lists the Slot "Helm" as "Head"                 | The Catalog tab must list exactly the game's Armor names: missing ['Helm'], not the game's ['Head']       |
      | the Catalog tab lists the Line "Crit" as "Crit Rate"            | The Catalog tab must list exactly the game's Base names: missing ['Crit'], not the game's ['Crit Rate']   |
      | the Catalog tab also lists the Slot "Ring" as "Armor"           | The Catalog tab must list exactly the game's Armor names: missing [], not the game's ['Ring']             |
      | the Kind column after the Catalog Slot is headed "Type"        | The Catalog tab needs a Kind column right after Slot                                                      |
      | the Catalog Line column is headed "Lines"                       | The Catalog tab has no Line column                                                                        |

  # --- The Path column ------------------------------------------------------------------------

  @R-PATH-01
  Scenario Outline: The Path of a build is what its Summary cell says; empty is fine when nothing depends on it
    Given the Path of "Jade PvE" <cell>
    When the sheet is read
    Then the path of "Jade PvE" is <path>

    Examples:
      | cell             | path      |
      | says "Bamboocut" | Bamboocut |
      | is empty         | not said  |

  @R-PATH-01 @R-VER-01a
  Scenario Outline: A build whose Path matters and is missing stops the reading and says where it goes
    Given the Path of "Wings PvP" <cell>
    When the sheet is read
    Then the reading stops with "No Path for <builds>. Ask the player which path each build uses (Bellstrike, Silkbind, Bamboocut or Stonesplit) and write it in the Path column of the Summary tab (a sheet without that column needs --resize)"

    Examples:
      | cell                        | builds |
      | is empty                    | Wings PvP (it equips Formless lines (Tambor · W)) |
      | is a column the sheet lacks | Healer PvP (it equips Formless lines (Paraguas · H)); Healer PvE (it equips Formless lines (Paraguas · H)); Tanque PvE (its guide asks for Max Stonesplit); Wings PvE (it equips Formless lines (Tambor · W)); Tanque PvP (its guide asks for Max Stonesplit); Wings PvP (it equips Formless lines (Tambor · W)) |

  @R-PATH-01 @R-VER-01a
  Scenario Outline: A Path the dropdown does not offer stops the reading: Formless is not a path
    Given the Path of "Wings PvP" says "<value>"
    When the sheet is read
    Then the reading stops with "Wings PvP: Path says '<value>' (must be Bellstrike, Silkbind, Bamboocut or Stonesplit, or empty)"

    Examples:
      | value    |
      | Formless |
      | silkbind |
      | Jade     |

  @R-PATH-01 @R-VER-01a
  Scenario: A guide with counts in the old shared Formless row says to rebuild the sheet
    Given the Guides row "Max Stonesplit" is named "Max Formless / Max Stonesplit"
    When the sheet is read
    Then the reading stops with "The Guides tab is from before the Path column: it has counts in Max Formless / Max Stonesplit or Min Formless for Tanque PvE, Tanque PvP. Rebuild the sheet with --resize, which moves them to each build's path"
