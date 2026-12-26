def test_filter_by_type(client, seeded):
    response = client.get("/transactions/?type=income")
    assert b"Nov salary" in response.data
    assert b"Nov bus" not in response.data


def test_filter_by_category(client, seeded):
    response = client.get(f"/transactions/?category_id={seeded['Groceries']}")
    assert b"Oct groceries" in response.data
    assert b"Nov groceries" in response.data
    assert b"Nov bus" not in response.data


def test_filter_by_month(client, seeded):
    response = client.get("/transactions/?month=2026-11")
    assert b"Nov bus" in response.data
    assert b"Oct groceries" not in response.data


def test_filter_by_date_range(client, seeded):
    response = client.get("/transactions/?date_from=2026-11-02&date_to=2026-11-15")
    assert b"Nov bus" in response.data
    assert b"Nov groceries" in response.data
    assert b"Nov salary" not in response.data


def test_month_overrides_date_range(client, seeded):
    response = client.get("/transactions/?month=2026-10&date_from=2026-11-01")
    assert b"Oct groceries" in response.data
    assert b"Nov bus" not in response.data


def test_invalid_date_shows_error_and_page_still_loads(client, seeded):
    response = client.get("/transactions/?date_from=abc")
    assert response.status_code == 200
    assert b"not valid" in response.data
    assert b"Nov bus" in response.data  # bad filter ignored


def test_from_after_to_shows_error(client, seeded):
    response = client.get("/transactions/?date_from=2026-12-01&date_to=2026-11-01")
    assert response.status_code == 200
    assert b"on or before" in response.data


def test_summary_totals_for_filtered_month(client, seeded):
    response = client.get("/transactions/?month=2026-11")
    assert b"5000.00" in response.data  # income
    assert b"250.00" in response.data   # expense
    assert b"4750.00" in response.data  # net


def test_no_match_message(client, seeded):
    response = client.get(f"/transactions/?type=income&category_id={seeded['Groceries']}")
    assert b"No transactions match" in response.data