from tests.conftest import future
from tests.test_events import insert_past_event


def search(client, headers, **params):
    resp = client.get("/api/events/search", params=params, headers=headers)
    assert resp.status_code == 200, resp.text
    return [e["code"] for e in resp.json()]


def seed(make_event):
    make_event(code="ROCK", name="Rock Night", venue="Main Arena", category="concert", price="50.00", starts_at=future(5))
    make_event(code="JAZZ", name="Jazz Evening", venue="Blue Hall", category="concert", price="30.00", starts_at=future(10))
    make_event(code="TECH", name="DevConf 2027", venue="Expo Centre", category="conference", price="200.00", starts_at=future(20))
    make_event(code="FOOT", name="City Derby", venue="Main Arena", category="sports", price="75.50", starts_at=future(40))


def test_search_requires_authentication(client):
    assert client.get("/api/events/search").status_code == 401


def test_search_without_filters_returns_all_upcoming_soonest_first(client, user_headers, make_event, db):
    seed(make_event)
    insert_past_event(db)
    assert search(client, user_headers) == ["ROCK", "JAZZ", "TECH", "FOOT"]


def test_search_by_name_is_case_insensitive_partial_match(client, user_headers, make_event):
    seed(make_event)
    assert search(client, user_headers, name="JAZZ") == ["JAZZ"]
    assert search(client, user_headers, name="night") == ["ROCK"]


def test_search_by_venue(client, user_headers, make_event):
    seed(make_event)
    assert search(client, user_headers, venue="arena") == ["ROCK", "FOOT"]


def test_search_by_category_is_exact_and_case_insensitive(client, user_headers, make_event):
    seed(make_event)
    assert search(client, user_headers, category="Concert") == ["ROCK", "JAZZ"]
    assert search(client, user_headers, category="conc") == []


def test_search_by_price_range_is_inclusive(client, user_headers, make_event):
    seed(make_event)
    assert search(client, user_headers, min_price="30", max_price="75.50") == ["ROCK", "JAZZ", "FOOT"]
    assert search(client, user_headers, min_price="100") == ["TECH"]
    assert search(client, user_headers, max_price="29.99") == []


def test_search_by_date_range(client, user_headers, make_event):
    seed(make_event)
    assert search(client, user_headers, date_from=future(8), date_to=future(25)) == ["JAZZ", "TECH"]
    assert search(client, user_headers, date_from=future(30)) == ["FOOT"]
    assert search(client, user_headers, date_to=future(6)) == ["ROCK"]


def test_search_combines_filters_with_and(client, user_headers, make_event):
    seed(make_event)
    assert search(client, user_headers, category="concert", max_price="40") == ["JAZZ"]
    assert search(client, user_headers, venue="main arena", category="sports") == ["FOOT"]


def test_search_never_returns_past_events(client, user_headers, db):
    insert_past_event(db, name="Past Rock Night")
    assert search(client, user_headers, name="rock") == []


def test_search_treats_wildcard_characters_literally(client, user_headers, make_event):
    seed(make_event)
    assert search(client, user_headers, name="%") == []
    assert search(client, user_headers, name="_") == []


def test_search_rejects_invalid_ranges_and_values(client, user_headers):
    for params in (
        {"min_price": "abc"},
        {"min_price": "-5"},
        {"min_price": "50", "max_price": "10"},
        {"date_from": "yesterday"},
        {"date_from": future(10), "date_to": future(5)},
    ):
        resp = client.get("/api/events/search", params=params, headers=user_headers)
        assert resp.status_code == 422, params
