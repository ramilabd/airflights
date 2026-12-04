"""Load, filter and rank flight offers."""

from decimal import Decimal
from typing import Any, Dict, List, Union

from airflights.auxiliary_func import (
    add_total_travel_time,
    get_flight_weights,
    get_segments,
)
from airflights.parser_xml import FILE_PATH, get_xml_tree


def get_all_flights() -> List[Dict[str, Any]]:
    """Return all onward offers with their total travel-time field."""
    root = get_xml_tree(FILE_PATH).getroot()
    offers = [
        get_route(flights)
        for flights in root.xpath("./PricedItineraries/Flights/OnwardPricedItinerary/Flights")
    ]
    return [add_total_travel_time(offer) for offer in offers]


def get_route(flights: Any) -> Dict[str, Any]:
    """Convert an XML Flights node into the legacy API offer structure."""
    route: Dict[str, Any] = {}

    for order, flight in enumerate(flights.findall("./Flight"), start=1):
        segment: Dict[str, str] = {}
        for element in flight.iter():
            if element is flight or element.text is None:
                continue
            segment[element.tag] = element.text.strip()
        route["flight{}".format(order)] = segment

    pricing_node = flights.find("../../Pricing")
    total_price = flights.find(
        '../../Pricing/ServiceCharges[@ChargeType="TotalAmount"]',
    )
    route["Price"] = {
        "TicketPrice": total_price.text.strip() if total_price is not None
        and total_price.text else None,
        "Currency": pricing_node.get("currency") if pricing_node is not None
        else None,
    }
    return route


def get_flights_sorted_price(
    flights: List[Dict[str, Any]],
    reverse: bool = False,
) -> List[Dict[str, Any]]:
    """Sort offers by total price."""
    return sorted(
        flights,
        key=lambda flight: Decimal(flight["Price"]["TicketPrice"]),
        reverse=reverse,
    )


def get_flights_sorted_time(
    flights: List[Dict[str, Any]],
    reverse: bool = False,
) -> List[Dict[str, Any]]:
    """Sort offers by total travel time."""
    return sorted(
        flights,
        key=lambda flight: flight["TotalTravelTime"],
        reverse=reverse,
    )


def get_flights_filtered_direction(
    source: str,
    destination: str,
    flights: List[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Return offers whose first and final airports match the requested pair."""
    filtered = []
    source_flights = get_all_flights() if flights is None else flights
    for offer in source_flights:
        segments = get_segments(offer)
        if segments and (
            segments[0].get("Source") == source
            and segments[-1].get("Destination") == destination
        ):
            filtered.append(offer)
    return filtered


def get_all_routes(
    return_set_airports: bool = False,
    flights: List[Dict[str, Any]] = None,
) -> Union[List[Dict[str, Any]], set]:
    """Return unique routes or the set of airport codes."""
    routes = {}
    airports = set()
    source_flights = get_all_flights() if flights is None else flights

    for offer in source_flights:
        segments = get_segments(offer)
        if not segments:
            continue

        airports.update(segment.get("Source") for segment in segments)
        airports.update(segment.get("Destination") for segment in segments)

        route: Dict[str, Any] = {
            "Source": segments[0]["Source"],
            "Destination": segments[-1]["Destination"],
        }
        if len(segments) == 2:
            route["Transfer"] = segments[0]["Destination"]
        elif len(segments) > 2:
            route["Transfers"] = [
                segment["Destination"] for segment in segments[:-1]
            ]

        route_key = (
            route["Source"],
            tuple(route.get("Transfers", [route.get("Transfer")])
                  if "Transfer" in route or "Transfers" in route else ()),
            route["Destination"],
        )
        routes[route_key] = route

    if return_set_airports:
        return airports
    return [routes[key] for key in sorted(routes)]


def get_optimal_route(
    source: str,
    destination: str,
    count: int = 10,
    flights: List[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Rank offers by the sum of their price and duration positions."""
    filtered = get_flights_filtered_direction(source, destination, flights)
    by_time = get_flights_sorted_time(filtered)
    by_price = get_flights_sorted_price(filtered)
    weights = get_flight_weights(by_time, by_price)
    return [
        flight
        for flight, _ in sorted(weights, key=lambda pair: pair[1])[:count]
    ]
