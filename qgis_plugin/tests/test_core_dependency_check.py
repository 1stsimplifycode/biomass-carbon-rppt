"""adapters/dependency_check.py has no qgis.core import, so it's testable
here even though it lives under adapters/ (see that module's docstring)."""
from adapters.dependency_check import DO_NOT_REINSTALL, REQUIRED_PACKAGES, check_dependencies, missing_packages


def test_numpy_scipy_matplotlib_never_in_installable_set():
    installable_names = {name for name, _pkg in REQUIRED_PACKAGES if name not in DO_NOT_REINSTALL}
    assert DO_NOT_REINSTALL.isdisjoint(installable_names)
    assert DO_NOT_REINSTALL == {"numpy", "scipy", "matplotlib"}


def test_check_dependencies_returns_bool_per_package():
    status = check_dependencies()
    assert set(status.keys()) == {name for name, _pkg in REQUIRED_PACKAGES}
    assert all(isinstance(v, bool) for v in status.values())


def test_missing_packages_excludes_always_present_set():
    # In THIS test environment (plain pytest, no QGIS), numpy/scipy/matplotlib
    # are installed (repo dependency), so missing_packages() should not raise.
    missing = missing_packages()
    missing_names = {name for name, _pkg in missing}
    assert missing_names.isdisjoint(DO_NOT_REINSTALL)
