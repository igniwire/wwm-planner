"""Steps shared by alternatives.feature and report_content.feature: one profile whose seven
pieces match the guide, so only the Disc slot decides.

pytest-bdd registers a step in the module that defines it, so a test module calls
use_disc_build_steps() to register these in its own namespace (stacklevel)."""
from builders import a_piece
from matching_build import DISC, MATCHING_BUILD_LINES
from pytest_bdd import given, parsers, when

from wwm_planner.domain import Inventory, Piece, Profile, count_key
from wwm_planner.solving import MilpSolver
from wwm_planner.verification import BuildVerifier

# use_disc_build_steps() -> its caller (the test module).
CALLER = 2
DISC_BUILD_PATH = "Stonesplit"


def split_lines(text):
    return [line.strip() for line in text.split(",")]


def disc(name, lines):
    return a_piece(name).in_slot(DISC).with_lines(*split_lines(lines))


def verify_disc_build(setup):
    """The profile "P" wants the seven matching pieces' lines plus the Disc lines of the guide."""
    guide = {}
    wanted = [line for slot, lines in MATCHING_BUILD_LINES.items() if slot != DISC
              for line in lines] + setup["disc_guide"]
    for line in wanted:
        row = count_key(line, DISC_BUILD_PATH)
        guide[row] = guide.get(row, 0) + 1
    profile = Profile("P", guide, tuple(setup["equipped"]), path=DISC_BUILD_PATH)
    return BuildVerifier(MilpSolver()).verify(Inventory(setup["pieces"], (profile,)))


def use_disc_build_steps():
    @given("seven relayed pieces that match the guide, and a Disc slot",
           target_fixture="setup", stacklevel=CALLER)
    def seven_matching_pieces():
        pieces = {slot: Piece(slot, slot, lines, relayed=True)
                  for slot, lines in MATCHING_BUILD_LINES.items() if slot != DISC}
        return {"pieces": pieces, "equipped": list(pieces), "disc_guide": []}

    @given(parsers.parse('the equipped Disc "{name}" with lines "{lines}" that can still retune '
                         'line {line_number:d}'), stacklevel=CALLER)
    def equipped_retunable_disc(setup, name, lines, line_number):
        setup["pieces"][name] = disc(name, lines).retuned_on(line_number).build()
        setup["equipped"].append(name)

    @given(parsers.parse('the equipped Disc "{name}" with lines "{lines}" that can still retune '
                         'line {line_number:d}, with an incomplete history'), stacklevel=CALLER)
    def equipped_retunable_disc_unknown_history(setup, name, lines, line_number):
        setup["pieces"][name] = (disc(name, lines).retuned_on(line_number)
                                 .with_incomplete_history().build())
        setup["equipped"].append(name)

    @given(parsers.parse('the equipped relayed Disc "{name}" with lines "{lines}"'),
           stacklevel=CALLER)
    def equipped_relayed_disc(setup, name, lines):
        setup["pieces"][name] = disc(name, lines).relayed().build()
        setup["equipped"].append(name)

    @given(parsers.parse('a spare relayed Disc "{name}" with lines "{lines}"'), stacklevel=CALLER)
    def spare_relayed_disc(setup, name, lines):
        setup["pieces"][name] = disc(name, lines).relayed().build()

    @given(parsers.parse('the guide asks for the Disc lines "{lines}"'), stacklevel=CALLER)
    def guide_disc_lines(setup, lines):
        setup["disc_guide"] = split_lines(lines)

    @when("the profile is verified", target_fixture="verified", stacklevel=CALLER)
    def verify_the_profile(setup):
        [result] = verify_disc_build(setup).profiles
        return result
