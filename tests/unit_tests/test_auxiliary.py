"""Unit tests for shared flight-analysis helpers."""

from datetime import timedelta

from airflights.auxiliary_func import (
    add_total_travel_time,
    formatting_time,
    get_flight_weights,
    get_segments,
)


def test_get_segments_orders_numeric_suffixes():
    offer = {
        "flight10": {"FlightNumber": "10"},
        "flight2": {"FlightNumber": "2"},
        "flight1": {"FlightNumber": "1"},
        "Price": {"TicketPrice": "10.00"},
    }

    assert [segment["FlightNumber"] for segment in get_segments(offer)] == [
        "1", "2", "10",
    ]


def test_add_total_travel_time_uses_last_segment():
    offer = {
        "flight1": {"DepartureTimeStamp": "2018-10-22T0800"},
        "flight2": {"ArrivalTimeStamp": "2018-10-22T1000"},
        "flight3": {"ArrivalTimeStamp": "2018-10-22T1230"},
    }

    result = add_total_travel_time(offer)

    assert result["TotalTravelTime"] == timedelta(hours=4, minutes=30)


def test_formatting_time_does_not_mutate_input():
    original = [{"TotalTravelTime": timedelta(hours=2)}]

    formatted = formatting_time(original)

    assert formatted[0]["TotalTravelTime"] == "2:00:00"
    assert isinstance(original[0]["TotalTravelTime"], timedelta)


def test_get_flight_weights_handles_duplicate_offers():
    first = {"id": "same"}
    second = {"id": "other"}
    by_time = [first, second, first]
    by_price = [second, first, first]

    weights = get_flight_weights(by_time, by_price)

    assert weights == [
        (first, 1),
        (second, 1),
        (first, 4),
    ]
