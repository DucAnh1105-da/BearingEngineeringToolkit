import pytest

from bearing_toolkit.cfd import load_rotating_wall_torque_csv


def test_loads_default_columns_and_assesses(tmp_path) -> None:
    path = tmp_path / "rotor_torque.csv"
    path.write_text(
        "iteration,torque_nm,other\n100,-0.120,1\n200,-0.121,2\n300,-0.1205,3\n",
        encoding="utf-8",
    )
    data = load_rotating_wall_torque_csv(path)
    assert data.iterations == (100, 200, 300)
    assert data.torque_values_nm == (-0.120, -0.121, -0.1205)
    assert data.assess().stable


def test_loads_custom_column_names_and_utf8_bom(tmp_path) -> None:
    path = tmp_path / "monitor.csv"
    path.write_text(
        "\ufeffTimeStep,WallMoment\n1,0.2\n2,0.201\n",
        encoding="utf-8",
    )
    data = load_rotating_wall_torque_csv(
        path, iteration_column="TimeStep", torque_column="WallMoment"
    )
    assert data.iterations == (1, 2)
    assert data.assess().stable


def test_ignores_empty_rows(tmp_path) -> None:
    path = tmp_path / "monitor.csv"
    path.write_text(
        "iteration,torque_nm\n1,0.1\n,\n2,0.101\n",
        encoding="utf-8",
    )
    data = load_rotating_wall_torque_csv(path)
    assert data.iterations == (1, 2)


@pytest.mark.parametrize(
    "contents",
    [
        "",
        "iteration,torque_nm\n",
        "iteration,torque_nm\n1,0.1\n",
        "iteration,torque_nm\n1,0.1\n1,0.2\n",
        "iteration,torque_nm\n2,0.1\n1,0.2\n",
        "iteration,torque_nm\n1.5,0.1\n2,0.2\n",
        "iteration,torque_nm\n1,nan\n2,0.2\n",
        "iteration,torque_nm\n1,0.1\n2,invalid\n",
        "iteration,torque_nm\n1,0.1,extra\n2,0.2,extra\n",
    ],
)
def test_rejects_invalid_csv_content(tmp_path, contents) -> None:
    path = tmp_path / "invalid.csv"
    path.write_text(contents, encoding="utf-8")
    with pytest.raises(ValueError):
        load_rotating_wall_torque_csv(path)


def test_rejects_missing_columns(tmp_path) -> None:
    path = tmp_path / "missing.csv"
    path.write_text("step,moment\n1,0.1\n2,0.2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="must contain columns"):
        load_rotating_wall_torque_csv(path)


def test_rejects_same_column_names(tmp_path) -> None:
    path = tmp_path / "same.csv"
    path.write_text("iteration,torque_nm\n1,0.1\n2,0.2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="must be different"):
        load_rotating_wall_torque_csv(
            path, iteration_column="iteration", torque_column="iteration"
        )


def test_missing_file_reports_path(tmp_path) -> None:
    with pytest.raises(OSError, match="could not read torque monitor CSV"):
        load_rotating_wall_torque_csv(tmp_path / "absent.csv")


def test_rejects_duplicate_header_names(tmp_path) -> None:
    path = tmp_path / "duplicate.csv"
    path.write_text(
        "iteration,torque_nm,torque_nm\n1,0.1,0.2\n2,0.2,0.3\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="header names must be unique"):
        load_rotating_wall_torque_csv(path)
