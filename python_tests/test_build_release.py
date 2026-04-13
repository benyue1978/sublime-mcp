from scripts import build_release


def test_release_package_files_support_packed_install() -> None:
    archive_paths = {archive_path for _, archive_path in build_release.iter_package_files()}

    assert ".python-version" in archive_paths
    assert ".no-sublime-package" not in archive_paths
    assert "Main.sublime-menu" in archive_paths
    assert "MCPServer.sublime-settings" in archive_paths
