import pandas as pd

from fuzzy import scan_fuzzy_duplicates


def test_dates_and_emails_are_never_offered_for_merging():
    df = pd.DataFrame({
        "Date": ["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"],
        "Email": ["ann@acme.com", "anne@acme.com", "bob@acme.com", "bob2@acme.com"],
        "City": ["Marseille", "Marseile", "Lyon", "Paris"],
    })
    scan = scan_fuzzy_duplicates(df)
    assert {g.column for g in scan.groups} == {"City"}
