Feature: Resizing the sheet
  The sheet grows with the player: more profile slots, and the weapons and godstats added to its
  Catalog tab in the dropdowns and the Guides rows. Resizing rebuilds the sheet and copies every
  cell the player wrote; a cell with no place in the new sheet stops it, named, and nothing is
  written. The new sheet needs a recalculation before it is read.

  Background:
    Given the sample sheet filled into the template

  @R-SHEET-01
  Scenario Outline: Resizing keeps every profile, guide, piece, box, step and history entry
    When the sheet is resized to <slots> profile slots
    Then the resized sheet has <slots> profile slots
    And the resized sheet holds the same player data

    Examples:
      | slots |
      | 8     |
      | 12    |

  @R-SHEET-01 @R-VER-02
  Scenario Outline: Resizing keeps the builds on hold
    Given the sheet marks "Healer PvP" and "Wings PvP" on hold
    When the sheet is resized to <slots> profile slots
    Then the resized sheet holds the same player data
    And the resized sheet has "Healer PvP" and "Wings PvP" on hold

    Examples:
      | slots |
      | 8     |
      | 12    |

  @R-SHEET-01 @R-VER-02
  Scenario: A sheet made before the On hold column gets it, with every build active
    Given the sheet has no On hold column
    When the sheet is resized to 8 profile slots
    Then the resized sheet has the On hold column, with no build on hold
    And the resized sheet holds the same player data

  @R-SHEET-01
  Scenario Outline: Boxes saved by LibreOffice, which writes them as formulas, are kept
    Given the boxes are saved as the formulas "=TRUE()" and "=FALSE()"
    When the sheet is resized to <slots> profile slots
    Then the resized sheet holds the same player data

    Examples:
      | slots |
      | 8     |
      | 12    |

  @R-SHEET-01
  Scenario: A sheet shrinks to the profiles it uses: the unticked boxes of the slots that go are not data
    Given the sheet uses only its first 5 profiles
    When the sheet is resized to 5 profile slots
    Then the resized sheet has 5 profile slots
    And the resized sheet holds the same player data

  @R-SHEET-01
  Scenario: A godstat added to the Catalog gets its Guides row and its place in the dropdown
    Given the Catalog tab also lists the Line "Art of Halberd DMG Boost" as "Godstat"
    When the sheet is resized to 8 profile slots
    Then the Guides rows of the resized sheet have "Art of Halberd DMG Boost" just before "Body"
    And the line dropdown of the resized sheet offers "Art of Halberd DMG Boost"
    And the resized sheet holds the same player data

  @R-SHEET-01
  Scenario: A weapon added to the Catalog gets its place in the slot dropdown
    Given the Catalog tab also lists the Slot "Halberd" as "Weapon"
    When the sheet is resized to 8 profile slots
    Then the slot dropdown of the resized sheet offers "Halberd"

  @R-SHEET-01
  Scenario: A column the player added after the profile boxes moves with them
    Given the Inventory has a column "Excluded in R" after its last one, with "Power" for the first piece
    When the sheet is resized to 12 profile slots
    Then the resized Inventory has the column "Excluded in R" after "Values (game order)", with "Power" for the first piece

  @R-SHEET-01
  Scenario: A sheet made before the Catalog tab gets one, with the template's lists
    Given the sheet has the hidden Dropdown options tab instead of the Catalog tab
    When the sheet is resized to 8 profile slots
    Then the resized sheet has a Catalog tab with the weapons "Fan, Umbrella, Mo Blade, Spear, Drum, Sword, Dual Blades, Rope Dart, Heng Blade, Dual Spears, Gauntlets"
    And the Guides rows of the resized sheet have "Art of Sword DMG Boost" just before "Body"
    And the resized sheet holds the same player data

  @R-SHEET-02
  Scenario Outline: Resizing writes the current version, whatever the sheet said
    Given the Summary cell A2 says "<before>"
    When the sheet is resized to 8 profile slots
    Then the Summary cell A2 of the resized sheet has the current version
    And the resize lists "<replaced>" as template text replaced

    Examples:
      | before               | replaced   |
      | Sheet version: 0.1.0 | nothing    |
      | my own note          | Summary!A2 |

  @R-SHEET-01
  Scenario: Template text the player's copy has different is replaced and listed
    Given the How to use cell B3 says "An older help text"
    When the sheet is resized to 8 profile slots
    Then the resize lists "How to use!B3" as template text replaced
    And the resize says "Template text replaced with the current template's: How to use!B3"

  @R-SHEET-01 @R-VER-01a
  Scenario Outline: A resize that would lose something stops, names it, and writes nothing
    Given <change>
    When the sheet is resized to <slots> profile slots
    Then the resize stops with "<message>"
    And no resized sheet is written

    Examples:
      | change                                              | slots | message                                                                                                                                                                                     |
      | nothing changes                                     | 6     | 6 profile slots cannot hold the 8 profiles of the sheet (Jade PvE, Jade PvP, Healer PvP, Healer PvE, Tanque PvE, Wings PvE, Tanque PvP, Wings PvP): ask for at least 8                     |
      | the Builds cell K5 says "my note"                   | 8     | These cells have no place in the resized sheet and would be lost: Builds!K5. Move what they hold (to Notes, or to a profile slot the new sheet has), or ask for more profile slots, then resize |
      | the Catalog tab no longer lists the Line "Vs. Player" | 8   | These cells have no place in the resized sheet and would be lost: Guides!C23, Guides!D23, Guides!H23, Guides!I23. Move what they hold (to Notes, or to a profile slot the new sheet has), or ask for more profile slots, then resize |
      | the Inventory cell B2 says "=B3"                    | 8     | These cells have no place in the resized sheet and would be lost: Inventory!B2. Move what they hold (to Notes, or to a profile slot the new sheet has), or ask for more profile slots, then resize |
      | the sheet has a tab "Notes"                         | 8     | The template has no Notes tab: move what it holds to Notes, or keep a copy of the sheet, then remove the tab and resize                                                                     |
      | the Builds cell A3 says "Jade PvE"                  | 8     | These cells have no place in the resized sheet and would be lost: Builds!A3. Move what they hold (to Notes, or to a profile slot the new sheet has), or ask for more profile slots, then resize |
      | the sheet has no Steps tab                          | 8     | The sheet has no Steps tab: it is not the template                                                                                                                                          |
      | the Guides cell J1 says "Origin"                    | 8     | The Guides tab has no 'Origin only (†)' header: the sheet is not the template, or was changed by hand                                                                                      |
      | the Guides cell A3 says "Powr"                      | 8     | The Guides rows are not the template's (changed by hand?): they must start with Max Phys and end with Max HP, with the godstats between them                                               |

  @R-SHEET-01
  Scenario: A catalog too long for Excel's formulas stops the resize
    Given the Catalog tab lists 60 more godstats
    When the sheet is resized to 8 profile slots
    Then the resize stops with a message that starts with "The sheet cannot be rebuilt: A formula is"

  @R-SHEET-01
  Scenario: The resized sheet goes to a new file, never over the one being read
    When the sheet is resized over itself
    Then the resize stops with "Write the resized sheet to a new file, not over the sheet being read"

  @R-SHEET-01
  Scenario Outline: The command line resizes the sheet and says what it wrote
    When the command line runs with "<arguments>"
    Then it exits with <code> and prints a line that starts with "<start>"

    Examples:
      | arguments                                       | code | start                                   |
      | --resize SHEET NEW --profiles 10                | 0    | Wrote NEW: 10 profile slots, 8 profiles |
      | --resize SHEET NEW                              | 0    | Wrote NEW: 8 profile slots, 8 profiles  |
      | --resize SHEET NEW --profiles 0                 | 1    | Error: A sheet needs at least 1 profile slot |
      | --resize SHEET NEW --profiles ten               | 2    | Usage: python -m wwm_planner            |
      | --resize SHEET                                  | 2    | Usage: python -m wwm_planner            |
      | --resize MISSING.xlsx NEW                       | 1    | Error: File not found: MISSING.xlsx     |
      | --resize notes.txt NEW                          | 1    | Error: Cannot open notes.txt as a spreadsheet |
      | --resize photos.xlsx NEW                        | 1    | Error: Cannot open photos.xlsx as a spreadsheet |

  # --- Sheets made before the Path column -----------------------------------------------------

  @R-SHEET-01 @R-PATH-01
  Scenario Outline: The counts of the old Formless rows move to each build's path
    Given the sheet was made before the Path column
    And its Path of "Tanque PvE" is written as "Stonesplit"
    And its Path of "Tanque PvP" is written as "<path>"
    And its old guide of "Tanque PvP" also asks for 2 "<line>"
    When the sheet is resized to <slots> profile slots
    Then the resized guide of "Tanque PvE" asks for 1 "Max Stonesplit"
    And the resized guide of "Tanque PvP" asks for <count> "<row>"
    And the resized sheet has the paths "Tanque PvE: Stonesplit, Tanque PvP: <path>"

    Examples:
      | path       | line         | count | row            | slots |
      | Stonesplit | Min Formless | 2     | Min Stonesplit | 8     |
      | Silkbind   | Min Formless | 2     | Min Silkbind   | 12    |
      | Silkbind   | Max Silkbind | 3     | Max Silkbind   | 8     |

  @R-SHEET-01 @R-PATH-01 @R-VER-01a
  Scenario: An old sheet with Formless counts and no path stops: only the player knows it
    Given the sheet was made before the Path column
    When the sheet is resized to 8 profile slots
    Then the resize stops with "Formless now counts as the path of each build, and the sheet does not say the path of Tanque PvE, Tanque PvP. Ask the player which one each uses (Bellstrike, Silkbind, Bamboocut or Stonesplit), write 'Path' in Summary I3 and each path below it, in the row of its profile, then resize"
    And no resized sheet is written

  @R-SHEET-01 @R-VER-01a
  Scenario: Two old counts that become one must be numbers
    Given the sheet was made before the Path column
    And its Path of "Tanque PvE" is written as "Stonesplit"
    And its Path of "Tanque PvP" is written as "Silkbind"
    And its old guide of "Tanque PvP" also has the text "two" in "Max Silkbind"
    When the sheet is resized to 8 profile slots
    Then the resize stops with "Guides!H11 of the resized sheet adds two counts of the old one, '1' and 'two': write both as numbers"
    And no resized sheet is written

  # --- Sheets that come back from another spreadsheet program --------------------------------

  @R-SHEET-01
  Scenario Outline: A sheet exported by another program keeps everything: History_ and the hidden options tab are undone
    Given the sheet was exported by another program, which named its options tab "<tab>"
    When the sheet is resized to <slots> profile slots
    Then the resized sheet holds the same player data
    And the resized sheet has the template's tabs
    And the line dropdown of the resized sheet offers "Max Formless"
    And the resize says "Hidden tab left out: <tab> (it only held the options of the dropdowns, which the new sheet has)"

    Examples:
      | tab                           | slots |
      | Opciones de lista desplegable | 8     |
      | Dropdown list options         | 12    |

  @R-SHEET-01
  Scenario: A sheet exported by another program after being resized can be resized again
    Given the sheet was exported by another program, which named its options tab "Options"
    And the exported sheet was resized and exported again
    When the sheet is resized to 8 profile slots
    Then the resized sheet holds the same player data

  @R-SHEET-01 @R-VER-01a
  Scenario Outline: A tab that is not only a copy of the options is never left out
    Given <change>
    When the sheet is resized to 8 profile slots
    Then the resize stops with "The template has no <tab> tab: move what it holds to Notes, or keep a copy of the sheet, then remove the tab and resize"
    And no resized sheet is written

    Examples:
      | change                                                                | tab      |
      | the sheet has a hidden tab "Mine" with "Power" and "my own note"      | Mine     |
      | the sheet has a hidden tab "Mine" with "Power" and "3"                | Mine     |
      | the sheet has a visible tab "Mine" with "Power" and "Crit"            | Mine     |
      | the sheet has a visible tab "History_" with "Power" and "Crit"        | History_ |
