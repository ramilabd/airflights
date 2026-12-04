"""Compare two parsed Aviasales search responses."""

from collections import defaultdict
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Tuple


def _signature(itinerary: Dict[str, Any]) -> Tuple[Any, ...]:
    """Build a schedule-independent identity for an itinerary."""
    # Match offers by the outbound route. Return segments are compared as
    # mutable conditions, so a round-trip offer can match a one-way offer.
    return tuple(
        (
            segment.get("Source"),
            segment.get("Destination"),
        )
        for segment in itinerary["onward"]
    )


def _segment_changes(before: List[Dict[str, Any]],
                     after: List[Dict[str, Any]],
                     direction: str) -> List[Dict[str, Any]]:
    changes = []
    fields = (
        "Carrier",
        "CarrierCode",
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
    )
    for index, (old_segment, new_segment) in enumerate(zip(before, after, strict=False)):
        for field in fields:
            old_value = old_segment.get(field)
            new_value = new_segment.get(field)
            if old_value != new_value:
                changes.append({
                    "field": "{}[{}].{}".format(direction, index, field),
                    "before": old_value,
                    "after": new_value,
                })
    if len(before) != len(after):
        changes.append({
            "field": "{}.segment_count".format(direction),
            "before": len(before),
            "after": len(after),
        })
        if len(before) > len(after):
            changes.append({
                "field": "{}.segments_removed".format(direction),
                "before": before[len(after):],
                "after": [],
            })
        else:
            changes.append({
                "field": "{}.segments_added".format(direction),
                "before": [],
                "after": after[len(before):],
            })
    return changes


def _pricing_changes(before: Dict[str, Any],
                     after: Dict[str, Any]) -> List[Dict[str, Any]]:
    changes = []
    if before.get("currency") != after.get("currency"):
        changes.append({
            "field": "pricing.currency",
            "before": before.get("currency"),
            "after": after.get("currency"),
        })

    old_passengers = before.get("passengers", {})
    new_passengers = after.get("passengers", {})
    for passenger in sorted(set(old_passengers) | set(new_passengers)):
        old_charges = old_passengers.get(passenger, {})
        new_charges = new_passengers.get(passenger, {})
        for charge in sorted(set(old_charges) | set(new_charges)):
            old_value = old_charges.get(charge)
            new_value = new_charges.get(charge)
            if old_value != new_value:
                changes.append({
                    "field": "pricing.{}.{}".format(passenger, charge),
                    "before": old_value,
                    "after": new_value,
                })
    return changes


def _describe_changes(before: Dict[str, Any],
                      after: Dict[str, Any]) -> List[Dict[str, Any]]:
    changes = []
    if before["type"] != after["type"]:
        changes.append({
            "field": "type",
            "before": before["type"],
            "after": after["type"],
        })

    changes.extend(_segment_changes(before["onward"], after["onward"], "onward"))
    changes.extend(_segment_changes(before["return"], after["return"], "return"))
    changes.extend(_pricing_changes(before["pricing"], after["pricing"]))

    if before.get("total_price") != after.get("total_price"):
        change = {
            "field": "total_price",
            "before": before.get("total_price"),
            "after": after.get("total_price"),
            "currency": after.get("currency") or before.get("currency"),
        }
        try:
            if (before.get("total_price") is not None
                    and after.get("total_price") is not None
                    and before.get("currency") == after.get("currency")):
                change["delta"] = str(
                    Decimal(after["total_price"]) - Decimal(before["total_price"])
                )
        except (InvalidOperation, TypeError):
            pass
        changes.append(change)
    return changes


def compare_itineraries(before: List[Dict[str, Any]],
                        after: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Return added, removed, changed and unchanged itineraries."""
    old_groups = defaultdict(list)
    new_groups = defaultdict(list)
    for itinerary in before:
        old_groups[_signature(itinerary)].append(itinerary)
    for itinerary in after:
        new_groups[_signature(itinerary)].append(itinerary)

    added = []
    removed = []
    changed = []
    unchanged = []

    for signature in sorted(set(old_groups) | set(new_groups), key=repr):
        old_items = old_groups.get(signature, [])
        new_items = new_groups.get(signature, [])
        shared_count = min(len(old_items), len(new_items))

        for index in range(shared_count):
            old_item = old_items[index]
            new_item = new_items[index]
            differences = _describe_changes(old_item, new_item)
            if differences:
                changed.append({
                    "before": old_item,
                    "after": new_item,
                    "changes": differences,
                })
            else:
                unchanged.append(new_item)

        removed.extend(old_items[shared_count:])
        added.extend(new_items[shared_count:])

    return {
        "summary": {
            "before": len(before),
            "after": len(after),
            "added": len(added),
            "removed": len(removed),
            "changed": len(changed),
            "unchanged": len(unchanged),
        },
        "added": added,
        "removed": removed,
        "changed": changed,
        "unchanged": unchanged,
    }
