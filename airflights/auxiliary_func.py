"""Shared helpers for flight data analysis."""

import json
from collections import defaultdict, deque
from datetime import datetime
from typing import Any, Dict, Iterable, List, Tuple


def get_segments(flight: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Return numbered flight segments in their original order."""
    return [
        flight[key]
        for key in sorted(
            (key for key in flight if key.startswith("flight")
             and key[6:].isdigit()),
            key=lambda key: int(key[6:]),
        )
    ]


def add_total_travel_time(flight: Dict[str, Any],
                          str_time: bool = False) -> Dict[str, Any]:
    """Add elapsed timestamp difference across all segments.

    The source XML does not include timezone offsets. This calculation
    preserves the partner's timestamp convention and cannot normalize
    different airport time zones.
    """
    segments = get_segments(flight)
    if not segments:
        raise ValueError("A flight offer must contain at least one segment")

    departure_time = segments[0]["DepartureTimeStamp"]
    arrival_time = segments[-1]["ArrivalTimeStamp"]
    time_delta = (
        datetime.strptime(arrival_time, "%Y-%m-%dT%H%M")
        - datetime.strptime(departure_time, "%Y-%m-%dT%H%M")
    )

    flight["TotalTravelTime"] = str(time_delta) if str_time else time_delta
    return flight


def formatting_time(flights: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return copies of offers with travel time serialized as a string."""
    return [
        {**flight, "TotalTravelTime": str(flight["TotalTravelTime"])}
        for flight in flights
    ]


def _flight_key(flight: Dict[str, Any]) -> str:
    """Create a stable, hashable identity for a complete offer."""
    return json.dumps(flight, sort_keys=True, default=str, separators=(",", ":"))


def get_flight_weights(
    sort_flight_time: List[Dict[str, Any]],
    sort_flight_price: List[Dict[str, Any]],
) -> List[Tuple[Dict[str, Any], int]]:
    """Sum ranking positions in time and price order in linear time.

    Duplicate offers are matched by occurrence, not collapsed into a set.
    """
    price_positions = defaultdict(deque)
    for index, flight in enumerate(sort_flight_price):
        price_positions[_flight_key(flight)].append(index)

    weights = []
    for time_index, flight in enumerate(sort_flight_time):
        positions = price_positions[_flight_key(flight)]
        if positions:
            price_index = positions.popleft()
            weights.append((flight, time_index + price_index))

    return weights
