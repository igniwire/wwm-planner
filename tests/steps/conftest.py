"""Steps shared by the retune features: a piece, what its lines offer, and the odds."""
from dataclasses import replace

from builders import a_piece
from pytest_bdd import given, parsers, then, when

from wwm_planner.domain import DEFAULT_CATALOG, PATH_MIN, Confidence
from wwm_planner.domain.lines import RETUNABLE_LINE_NUMBERS
from wwm_planner.reporting import format_odds
from wwm_planner.retuning import LIBRARIES, library_odds, retune_outcomes

ALL_LINE_NUMBERS = (1, *RETUNABLE_LINE_NUMBERS)


def split_lines(text):
    return [line.strip() for line in text.split(",") if line.strip()]


def piece_of(subject):
    return subject["piece"] if "piece" in subject else subject["builder"].build()


def offered(subject, line_number):
    return retune_outcomes(piece_of(subject), line_number)


# --- Given --------------------------------------------------------------------------------

@given(parsers.parse('a {slot} with lines "{lines}"'), target_fixture="subject")
def a_piece_with_lines(slot, lines):
    return {"builder": a_piece().in_slot(slot).with_lines(*split_lines(lines))}


@given("it is relayed")
def it_is_relayed(subject):
    subject["builder"].relayed()


@given(parsers.parse("it was retuned on line {line_number:d}"))
def it_was_retuned_on(subject, line_number):
    subject["builder"].retuned_on(line_number)


@given(parsers.parse('"{outcomes}" was recorded as already retuned out'))
def recorded_as_retuned_out(subject, outcomes):
    subject["builder"].with_recorded_as_retuned_out(*split_lines(outcomes))


@given("its retune history is incomplete")
def history_is_incomplete(subject):
    subject["builder"].with_incomplete_history()


@given(parsers.parse('the sample sheet piece "{name}"'), target_fixture="subject")
def a_sample_sheet_piece(sample_sheet, name):
    pieces, _, _ = sample_sheet
    return {"piece": pieces[name]}


@given(parsers.parse('the sample sheet piece "{name}" as if it were not relayed'),
       target_fixture="subject")
def a_sample_sheet_piece_not_relayed(sample_sheet, name):
    pieces, _, _ = sample_sheet
    return {"piece": replace(pieces[name], relayed=False)}


# --- When ---------------------------------------------------------------------------------

@when(parsers.parse("line {line_number:d} is retuned with {library}"), target_fixture="retune")
def retuned_with(subject, line_number, library):
    outcomes = {line: outcome for line, outcome in offered(subject, line_number).items()
                if library in outcome.libraries}
    return {"outcomes": outcomes}


# --- Then: what is offered ----------------------------------------------------------------

@then(parsers.parse("line {line_number:d} offers nothing"))
def offers_nothing(subject, line_number):
    assert offered(subject, line_number) == {}


@then("lines 2, 3, 4 and 5 offer outcomes")
def lines_two_to_five_offer(subject):
    assert all(offered(subject, number) for number in RETUNABLE_LINE_NUMBERS)


@then("no line offers anything")
def no_line_offers(subject):
    assert all(offered(subject, number) == {} for number in ALL_LINE_NUMBERS)


@then(parsers.parse("only line {line_number:d} offers outcomes"))
def only_that_line_offers(subject, line_number):
    assert [number for number in ALL_LINE_NUMBERS if offered(subject, number)] == [line_number]


@then(parsers.parse('line {line_number:d} does not offer "{outcome}"'))
def does_not_offer(subject, line_number, outcome):
    assert outcome not in offered(subject, line_number)


@then(parsers.parse('line {line_number:d} with {library} offers exactly "{outcomes}"'))
def library_offers_exactly(subject, line_number, library, outcomes):
    from_library = {line for line, outcome in offered(subject, line_number).items()
                    if library in outcome.libraries}
    assert from_library == set(split_lines(outcomes))


@then("no line offers an origin-only line or a path Min")
def no_origin_only_or_path_min(subject):
    for number in ALL_LINE_NUMBERS:
        assert not set(offered(subject, number)) & (DEFAULT_CATALOG.origin_only | PATH_MIN)


@then(parsers.parse('line {line_number:d} offers "{outcome}" without flags'))
def offers_without_flags(subject, line_number, outcome):
    assert offered(subject, line_number)[outcome].flags == ()


@then(parsers.parse('line {line_number:d} offers "{outcome}" flagged "{reason}" ({confidence})'))
def offers_flagged(subject, line_number, outcome, reason, confidence):
    flags = offered(subject, line_number)[outcome].flags
    assert (reason, Confidence(confidence)) in {(flag.reason, flag.confidence) for flag in flags}


@then(parsers.parse('every outcome of line {line_number:d} is flagged "{reason}" ({confidence})'))
def every_outcome_flagged(subject, line_number, reason, confidence):
    outcomes = offered(subject, line_number).values()
    assert outcomes
    for outcome in outcomes:
        assert (reason, Confidence(confidence)) in {(f.reason, f.confidence) for f in outcome.flags}


@then(parsers.parse('line {line_number:d} offers everything the libraries list except "{current}"'))
def offers_everything_but_current(subject, line_number, current):
    slot = piece_of(subject).slot
    listed = {line for library in LIBRARIES for line in library.options(slot)}
    assert set(offered(subject, line_number)) == listed - {current}


@then(parsers.parse('line {line_number:d} offers "{outcome}" only from {library}'))
def offers_only_from(subject, line_number, outcome, library):
    assert offered(subject, line_number)[outcome].libraries == (library,)


@then(parsers.parse('the odds for "{wanted}" on line {line_number:d} are "{expected}"'))
def odds_are(subject, wanted, line_number, expected):
    odds = library_odds(piece_of(subject), line_number, wanted)
    assert " · ".join(f"{entry.library} {format_odds(entry)}" for entry in odds) == expected


# --- Then: in-game previews ---------------------------------------------------------------

@then(parsers.parse('every outcome the game showed is offered: "{shown}"'))
def shown_outcomes_are_offered(retune, shown):
    retune["shown"] = set(split_lines(shown))
    missing = retune["shown"] - set(retune["outcomes"])
    assert not missing, f"too restrictive: the game showed {sorted(missing)}"


@then("every other outcome offered is flagged")
def other_outcomes_are_flagged(retune):
    unflagged = {line for line, outcome in retune["outcomes"].items()
                 if not outcome.flags and line not in retune["shown"]}
    assert not unflagged, f"offered without a flag but not shown by the game: {sorted(unflagged)}"
