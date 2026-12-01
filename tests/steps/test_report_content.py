"""Steps for features/report_content.feature."""
from disc_build_steps import use_disc_build_steps, verify_disc_build
from pytest_bdd import parsers, scenarios, then, when

from wwm_planner.reporting import ReportPresenter

scenarios("../features/report_content.feature")
use_disc_build_steps()


@when("the report is written", target_fixture="report")
def the_report_is_written(setup):
    return ReportPresenter().render(verify_disc_build(setup), setup["pieces"])


@then(parsers.parse('the report has the line "{line}"'))
def report_has_the_line(report, line):
    assert line in [text.strip() for text in report.splitlines()], report
