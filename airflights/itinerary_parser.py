"""Parse complete Aviasales partner-search XML responses."""

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from lxml import etree


DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"
DEFAULT_SEARCH_FILES = {
    "round_trip": DEFAULT_DATA_DIR / "RS_Via-3.xml",
    "one_way": DEFAULT_DATA_DIR / "RS_ViaOW.xml",
}


def _text(element: Any, path: str) -> Optional[str]:
    node = element.find(path)
    if node is None or node.text is None:
        return None
    return node.text.strip()


def _parse_segments(itinerary: Any) -> List[Dict[str, Optional[str]]]:
    flights_node = itinerary.find("./Flights")
    if flights_node is None:
        return []

    segments = []
    for flight in flights_node.findall("./Flight"):
        carrier = flight.find("./Carrier")
        segment = {
            "Carrier": carrier.text.strip() if carrier is not None and carrier.text else None,
            "CarrierCode": carrier.get("id") if carrier is not None else None,
        }
        for field in (
            "FlightNumber",
            "Source",
            "Destination",
            "DepartureTimeStamp",
            "ArrivalTimeStamp",
            "Class",
            "NumberOfStops",
            "FareBasis",
            "TicketType",
            "WarningText",
        ):
            segment[field] = _text(flight, field)
        segments.append(segment)
    return segments


def _parse_pricing(flights_node: Any) -> Dict[str, Any]:
    pricing_node = flights_node.find("./Pricing")
    if pricing_node is None:
        return {"currency": None, "passengers": {}}

    passengers: Dict[str, Dict[str, str]] = {}
    for charge in pricing_node.findall("./ServiceCharges"):
        passenger_type = charge.get("type", "Unknown")
        charge_type = charge.get("ChargeType", "Unknown")
        passengers.setdefault(passenger_type, {})[charge_type] = (
            charge.text.strip() if charge.text else ""
        )

    return {
        "currency": pricing_node.get("currency"),
        "passengers": passengers,
    }


def _adult_total(pricing: Dict[str, Any]) -> Optional[str]:
    passengers = pricing["passengers"]
    adult = passengers.get("SingleAdult", {})
    if "TotalAmount" in adult:
        return adult["TotalAmount"]
    for charges in passengers.values():
        if "TotalAmount" in charges:
            return charges["TotalAmount"]
    return None


@lru_cache(maxsize=4)
def parse_itineraries(file_path: Path) -> List[Dict[str, Any]]:
    """Parse onward and optional return segments plus all passenger fares."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    root = etree.parse(str(file_path), parser).getroot()
    results = []

    for flights_node in root.xpath("./PricedItineraries/Flights"):
        onward_node = flights_node.find("./OnwardPricedItinerary")
        return_node = flights_node.find("./ReturnPricedItinerary")
        onward = _parse_segments(onward_node) if onward_node is not None else []
        returning = _parse_segments(return_node) if return_node is not None else []
        pricing = _parse_pricing(flights_node)

        results.append({
            "type": "round_trip" if returning else "one_way",
            "onward": onward,
            "return": returning,
            "pricing": pricing,
            "total_price": _adult_total(pricing),
            "currency": pricing["currency"],
        })

    return results
