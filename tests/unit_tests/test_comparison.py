"""Tests for parsing and comparing partner search responses."""

from airflights.comparison import compare_itineraries
from airflights.itinerary_parser import DEFAULT_SEARCH_FILES, parse_itineraries


def test_parse_round_trip_search():
    itineraries = parse_itineraries(DEFAULT_SEARCH_FILES["round_trip"])

    assert len(itineraries) == 200
    assert all(item["onward"] for item in itineraries)
    assert all(item["return"] for item in itineraries)
    assert all(item["currency"] == "SGD" for item in itineraries)
    assert all(item["total_price"] is not None for item in itineraries)


def test_parse_one_way_search():
    itineraries = parse_itineraries(DEFAULT_SEARCH_FILES["one_way"])

    assert len(itineraries) == 172
    assert all(item["onward"] for item in itineraries)
    assert all(not item["return"] for item in itineraries)
    assert all(item["type"] == "one_way" for item in itineraries)


def test_compare_searches_matches_outbound_and_detects_changes():
    before = parse_itineraries(DEFAULT_SEARCH_FILES["round_trip"])
    after = parse_itineraries(DEFAULT_SEARCH_FILES["one_way"])

    result = compare_itineraries(before, after)

    assert result["summary"]["before"] == 200
    assert result["summary"]["after"] == 172
    assert result["summary"]["changed"] > 0
    assert (
        result["summary"]["added"]
        + result["summary"]["changed"]
        + result["summary"]["unchanged"]
        == result["summary"]["after"]
    )
    assert (
        result["summary"]["removed"]
        + result["summary"]["changed"]
        + result["summary"]["unchanged"]
        == result["summary"]["before"]
    )


def test_compare_itineraries_reports_price_and_schedule_changes():
    before = [{
        "type": "one_way",
        "onward": [{
            "CarrierCode": "AI",
            "FlightNumber": "100",
            "Source": "DXB",
            "Destination": "BKK",
            "DepartureTimeStamp": "2018-10-22T0005",
            "ArrivalTimeStamp": "2018-10-22T0445",
            "Class": "Y",
        }],
        "return": [],
        "pricing": {
            "currency": "SGD",
            "passengers": {"SingleAdult": {"TotalAmount": "100.00"}},
        },
        "total_price": "100.00",
        "currency": "SGD",
    }]
    after = [{
        "type": "one_way",
        "onward": [{
            "CarrierCode": "AI",
            "FlightNumber": "100",
            "Source": "DXB",
            "Destination": "BKK",
            "DepartureTimeStamp": "2018-10-22T0105",
            "ArrivalTimeStamp": "2018-10-22T0545",
            "Class": "Y",
        }],
        "return": [],
        "pricing": {
            "currency": "SGD",
            "passengers": {"SingleAdult": {"TotalAmount": "125.00"}},
        },
        "total_price": "125.00",
        "currency": "SGD",
    }]

    result = compare_itineraries(before, after)

    assert result["summary"]["changed"] == 1
    fields = {item["field"] for item in result["changed"][0]["changes"]}
    assert "onward[0].DepartureTimeStamp" in fields
    assert "pricing.SingleAdult.TotalAmount" in fields
    assert "total_price" in fields


def test_compare_itineraries_reports_added_and_removed_routes():
    old = [{
        "type": "one_way",
        "onward": [{
            "CarrierCode": "AI",
            "FlightNumber": "100",
            "Source": "DXB",
            "Destination": "BKK",
        }],
        "return": [],
        "pricing": {"currency": "SGD", "passengers": {}},
        "total_price": None,
        "currency": "SGD",
    }]
    new = [{
        "type": "one_way",
        "onward": [{
            "CarrierCode": "QR",
            "FlightNumber": "200",
            "Source": "DXB",
            "Destination": "DOH",
        }],
        "return": [],
        "pricing": {"currency": "SGD", "passengers": {}},
        "total_price": None,
        "currency": "SGD",
    }]

    result = compare_itineraries(old, new)

    assert result["summary"]["added"] == 1
    assert result["summary"]["removed"] == 1
    assert result["summary"]["changed"] == 0



def test_compare_searches_api_endpoint(test_client):
    response = test_client.get("/compare_searches")

    assert response.status_code == 200
    payload = response.get_json()
    assert set(payload) == {"summary", "added", "removed", "changed", "unchanged"}
    assert payload["summary"]["before"] == 200
    assert payload["summary"]["after"] == 172



def test_compare_itineraries_describes_removed_return_segments():
    outbound = [{
        "CarrierCode": "AI",
        "FlightNumber": "100",
        "Source": "DXB",
        "Destination": "BKK",
    }]
    return_segment = {
        "CarrierCode": "AI",
        "FlightNumber": "101",
        "Source": "BKK",
        "Destination": "DXB",
    }
    pricing = {"currency": "SGD", "passengers": {}}
    before = [{
        "type": "round_trip",
        "onward": outbound,
        "return": [return_segment],
        "pricing": pricing,
        "total_price": None,
        "currency": "SGD",
    }]
    after = [{
        "type": "one_way",
        "onward": outbound,
        "return": [],
        "pricing": pricing,
        "total_price": None,
        "currency": "SGD",
    }]

    result = compare_itineraries(before, after)
    fields = {item["field"]: item for item in result["changed"][0]["changes"]}

    assert fields["return.segments_removed"]["before"] == [return_segment]
    assert fields["return.segments_removed"]["after"] == []
