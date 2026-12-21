import pandas as pd

from cleaning import CleaningOptions, apply_cleaning


def _clean(values, dayfirst=True):
    df = pd.DataFrame({"Signup Date": values})
    out, log = apply_cleaning(df, CleaningOptions(fix_dates=True, dayfirst=dayfirst))
    return out["Signup Date"], log


def test_mixed_formats_are_all_converted():
    col, _ = _clean(["2024-01-05", "05/01/2024", "March 3 2024", "2024/04/01"])
    assert [pd.Timestamp(v).date().isoformat() for v in col] == [
        "2024-01-05", "2024-01-05", "2024-03-03", "2024-04-01",
    ]


def test_iso_dates_are_not_flipped_by_day_first():
    col, _ = _clean(["2024-01-05", "2024-02-10"])
    assert pd.Timestamp(col.iloc[0]).month == 1


def test_unreadable_dates_are_kept_not_blanked():
    col, log = _clean(["2024-01-05", "2024-02-10", "2024-03-03", "sometime soon"])
    assert col.iloc[3] == "sometime soon"
    assert col.iloc[0] == "2024-01-05"
    assert any("could not be read" in s for s in log.steps)


def test_day_first_column_is_read_one_way_even_when_option_is_off():
    # 13/01 can only be day-first, so 05/01 must be 5 January too, not 1 May.
    col, log = _clean(["05/01/2024", "13/01/2024", "20/01/2024", "02/02/2024"], dayfirst=False)
    assert [pd.Timestamp(v).date().isoformat() for v in col] == [
        "2024-01-05", "2024-01-13", "2024-01-20", "2024-02-02",
    ]
    assert any("read day-first" in s for s in log.steps)


def test_month_first_column_is_read_one_way_even_when_option_is_on():
    col, _ = _clean(["01/05/2024", "01/13/2024"], dayfirst=True)
    assert [pd.Timestamp(v).date().isoformat() for v in col] == ["2024-01-05", "2024-01-13"]


def test_conflicting_orders_are_flagged():
    _, log = _clean(["13/01/2024", "01/13/2024"], dayfirst=True)
    assert any("mixes day-first and month-first" in s for s in log.steps)


def test_times_survive_when_an_unreadable_value_stays():
    col, _ = _clean(["2024-01-05 14:30", "2024-01-06 09:15", "2024-01-07 08:00", "soon"])
    assert col.iloc[0] == "2024-01-05 14:30"
    assert col.iloc[3] == "soon"
