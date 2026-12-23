import logging

import allure
import pytest
from selenium.webdriver.support.ui import WebDriverWait

from tests.admin_portal.memberships.conftest import open_memberships_page


LOG = logging.getLogger(__name__)

_FORMAT_SUFFIXES = {"csv": ".csv", "xlsx": ".xlsx", "xls": ".xls"}


def completed_downloads(download_dir):
    """Return completed downloaded files."""
    return [
        path
        for path in download_dir.iterdir()
        if path.is_file() and not path.name.endswith(".crdownload")
    ]


def wait_for_membership_download(browser, download_dir, before_files):
    """Wait for a new completed file to appear and return the new files."""
    LOG.info("Waiting for membership export download")
    WebDriverWait(browser, 20).until(
        lambda driver: len(set(completed_downloads(download_dir)) - before_files) > 0
    )
    return set(completed_downloads(download_dir)) - before_files


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Download")
@allure.title("MB-EXP-001 Verify Download Memberships button functionality")
@pytest.mark.export
def test_download_memberships_starts_file_download(browser, tmp_path):

    LOG.info("Configuring Chrome download directory: %s", tmp_path)
    browser.execute_cdp_cmd(
        "Browser.setDownloadBehavior",
        {
            "behavior": "allow",
            "downloadPath": str(tmp_path),
        }
    )

    memberships_page = open_memberships_page(browser)
    before_files = set(completed_downloads(tmp_path))
    memberships_page.click_download_memberships()
    downloaded_files = wait_for_membership_download(browser, tmp_path, before_files)

    assert downloaded_files
    assert all(file.stat().st_size > 0 for file in downloaded_files)


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Download")
@allure.title("MB-EXP-003 Verify downloaded file format matches the dialog's selected format")
@pytest.mark.export
def test_download_memberships_file_format(browser, tmp_path):

    LOG.info("Verifying membership export file format")
    browser.execute_cdp_cmd(
        "Browser.setDownloadBehavior",
        {
            "behavior": "allow",
            "downloadPath": str(tmp_path),
        }
    )

    memberships_page = open_memberships_page(browser)
    memberships_page.open_export_dialog()
    export_format = memberships_page.get_export_format()
    expected_suffix = _FORMAT_SUFFIXES.get(export_format.lower())
    assert expected_suffix, (
        "Unrecognized export format %r — update _FORMAT_SUFFIXES" % export_format
    )

    before_files = set(completed_downloads(tmp_path))
    memberships_page.click_export_confirm()
    downloaded_files = wait_for_membership_download(browser, tmp_path, before_files)

    assert downloaded_files
    assert any(
        file.suffix.lower() == expected_suffix for file in downloaded_files
    ), "expected a %s file, got %s" % (
        expected_suffix, [f.name for f in downloaded_files]
    )


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Download")
@allure.title("NXTDEV-4125 Export format dropdown closes the dialog instead of applying the selection")
@pytest.mark.export
@pytest.mark.xfail(
    strict=False,
    reason=(
        "Confirmed live (2026-12-03): clicking ANY option in the Export "
        "dialog's 'Export as' dropdown (not just CSV) closes the whole "
        "dialog instead of changing the selected format — consistent with "
        "the dropdown menu being portalled outside the dialog's own DOM "
        "subtree, so the dialog's click-outside-to-close handler fires. "
        "The format can never actually be changed from its default via the "
        "UI as a result. Matches L-13 (\"Export as CSV / XLSX\"). Reports "
        "XPASS once fixed."
    ),
)
def test_export_format_dropdown_applies_selection_without_closing_dialog(browser):

    LOG.info("Validating export format dropdown selection does not close the dialog")
    memberships_page = open_memberships_page(browser)

    assert not memberships_page.export_format_dropdown_closes_dialog()


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Download")
@allure.title("MB-EXP-002 Export filtered memberships starts file download")
@pytest.mark.export
def test_download_filtered_memberships_starts_file_download(browser, tmp_path):

    LOG.info("Verifying filtered membership export downloads a file")
    browser.execute_cdp_cmd(
        "Browser.setDownloadBehavior",
        {
            "behavior": "allow",
            "downloadPath": str(tmp_path),
        }
    )

    memberships_page = open_memberships_page(browser)
    memberships_page.open_filter_panel()
    memberships_page.select_membership_type_filter("Recurring")
    memberships_page.apply_filters()

    before_files = set(completed_downloads(tmp_path))
    memberships_page.click_download_memberships()
    downloaded_files = wait_for_membership_download(browser, tmp_path, before_files)

    assert downloaded_files
    assert all(file.stat().st_size > 0 for file in downloaded_files)
