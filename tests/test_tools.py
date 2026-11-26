import pytest
import tools


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """Privremeni sandbox, da testovi ne diraju pravi sandbox/."""
    monkeypatch.setattr(tools, "SANDBOX", tmp_path.resolve())
    return tmp_path


def test_write_then_read(sandbox):
    tools.write_file("a.py", "x = 1")
    assert tools.read_file("a.py") == "x = 1"


def test_read_outside_sandbox_refused(sandbox):
    with pytest.raises(ValueError):
        tools.read_file("../.env")


def test_write_outside_sandbox_refused(sandbox):
    with pytest.raises(ValueError):
        tools.write_file("../evil.py", "x")


def test_write_to_test_file_refused(sandbox):
    with pytest.raises(ValueError):
        tools.write_file("test_calc.py", "# pokvareno")


def test_list_files(sandbox):
    tools.write_file("a.py", "x = 1")
    assert "a.py" in tools.list_files()

# import pytest
# from tools import read_file, write_file
#
# def test_read_outside_sandbox_refused():
#     with pytest.raises(ValueError):
#         read_file("../.env")
#
# def test_write_to_test_file_refused():
#     with pytest.raises(ValueError):
#         write_file("test_calc.py", "# pokvareno")