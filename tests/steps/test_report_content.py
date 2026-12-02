"""Steps for features/report_content.feature."""
from disc_build_steps import use_disc_build_steps, verify_disc_build
from pytest_bdd import given, parsers, scenarios, then, when

from wwm_planner.reporting import ReportPresenter

scenarios("../features/report_content.feature")
use_disc_build_steps()


@given(parsers.parse('the guide of "P" was derived from "{pve_profile}"'))
def guide_was_derived(setup, pve_profile):
    setup["guide_derived_from"] = pve_profile


@when("the report is written", target_fixture="report")
def the_report_is_written(setup):
    return ReportPresenter().render(verify_disc_build(setup))


@then(parsers.parse('the report has the line "{line}"'))
def report_has_the_line(report, line):
    assert line in [text.strip() for text in report.splitlines()], report


@then("the report says nothing about a derived guide")
def no_derived_guide(report):
    assert "guide derived from" not in report
