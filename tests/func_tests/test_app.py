# -*- coding: utf8 -*-
"""Functional tests of the application."""

import random
import string

import jsonschema
from tests.func_tests.set_json_schemes import (
    flight1_flight2_scheme,
    flight1_scheme,
    min_route_scheme,
    route_scheme,
)


def test_cls_mainpage(test_client):
    """Testing a resource: '/'.

        Testing a resource represented by the class MainPage.
        Check the availability of the main page and the type of data returned.

    Args:
        test_client (fixture class flask.testing.FlaskClient): application
            Flask for functionaly testing.
    """
    assert test_client.get('/').status_code == 200
    assert test_client.get('/').headers['Content-Type'] == 'text/html'


def test_cls_docs(test_client):
    """Testing a resource: '/docs'.

        Testing a resource represented by the class Docs.
        Check redirection to another url.

    Args:
        test_client (fixture class flask.testing.FlaskClient): application
            Flask for functionaly testing.
    """
    assert test_client.get('/docs').status_code == 302


def test_cls_flights(test_client):
    """Testing a resource: '/all_flights'.

        Testing a resource represented by the class Flights.

    Args:
        test_client (fixture: class flask.testing.FlaskClient): application
            Flask for functionaly testing.
    """
    assert test_client.get(
        '/all_flights',
    ).headers['Content-Type'] == 'application/json'

    assert is_corresponds_to_jsonscheme(
        test_client.get('/all_flights').get_json(force=True),
    )


def test_cls_routes(test_client):
    """Testing a resource: '/all_routes'.

        Testing a resource represented by the class Routes.

    Args:
        test_client (fixture: class flask.testing.FlaskClient): application
            Flask for functionaly testing.
    """
    response_json = test_client.get(
        '/all_routes',
    ).get_json(force=True)

    is_json_valide = True
    for route in response_json:
        if 'Transfer' in route:
            scheme = route_scheme
        else:
            scheme = min_route_scheme

        try:
            jsonschema.validate(route, scheme)
        except jsonschema.exceptions.ValidationError:
            is_json_valide = False

        assert test_client.get(
            '/all_routes',
        ).headers['Content-Type'] == 'application/json'

        assert is_json_valide


def test_sorting_classes(test_client, get_routes_in_parts):
    """Testing a resources represented by the classes.

        Classes:
        Direction, SortedPrice, SortedTime, OptimalRoutes.

    Args:
        test_client (fixture: class flask.testing.FlaskClient): application
            Flask for functionaly testing.
        get_routes_in_parts (fixture): returns each route from the list
            separately. Each route is represented by a dictionary,
            dictionary of the form:
            {'Source': ..., 'Transfer': ..., 'Destination': ...}.
    """
    urls = [
        '/all_flights/sorted_by_direction/<source>/<destination>',
        '/all_flights/sorted_by_price/<source>/<destination>',
        '/all_flights/sorted_by_time/<source>/<destination>',
        '/all_flights/optimal_routes/<source>/<destination>',
    ]

    for url_template in urls:
        for route in get_routes_in_parts:
            url = url_template.replace(
                "<source>", route.get("Source"),
            ).replace(
                "<destination>", route.get("Destination"),
            )

            response_json = test_client.get(url)

            assert response_json.status_code == 200
            assert response_json.headers['Content-Type'] == 'application/json'
            assert response_json.get_json(force=True)
            assert is_corresponds_to_jsonscheme(
                response_json.get_json(force=True),
            )


def test_sorting_classes_on_incorrect_parameters(test_client):
    """Testing a resources represented by the classes.

        Testing for incorrect parameters in the query string.
        Classes: Direction, SortedPrice, SortedTime, OptimalRoutes.

    Args:
        test_client (fixture: class flask.testing.FlaskClient): application
            Flask for functionaly testing.
    """
    urls = [
        '/all_flights/sorted_by_direction/<source>/<destination>',
        '/all_flights/sorted_by_price/<source>/<destination>',
        '/all_flights/sorted_by_time/<source>/<destination>',
        '/all_flights/optimal_routes/<source>/<destination>',
    ]
    random_chars = string.ascii_letters + string.digits

    for url in urls:
        source = ''.join(random.sample(random_chars, random.randint(1, 3)))
        destination = ''.join(
            random.sample(random_chars, random.randint(1, 3)),
        )

        url = url.replace('<source>', source).replace(
            '<destination>',
            destination,
        )

        assert test_client.get(url).status_code == 404
        assert not test_client.get(url).get_json(force=True)


def is_corresponds_to_jsonscheme(response_json):
    """Validate of response to the specified scheme.

    Args:
        response_json (json): response of the function.

    Returns:
        bool: True - corresponds to the specified scheme,
            False - does not match the specified scheme.
    """
    is_json_valide = True
    for flight in response_json:
        if flight.get('flight2') is None:
            scheme = flight1_scheme
        else:
            scheme = flight1_flight2_scheme

        try:
            jsonschema.validate(flight, scheme)
        except jsonschema.exceptions.ValidationError:
            is_json_valide = False

    return is_json_valide



def test_sorting_endpoints_support_descending_order(test_client):
    price_response = test_client.get(
        "/all_flights/sorted_by_price/DXB/BKK?order=desc",
    )
    time_response = test_client.get(
        "/all_flights/sorted_by_time/DXB/BKK?order=desc",
    )

    assert price_response.status_code == 200
    assert time_response.status_code == 200

    prices = [
        float(flight["Price"]["TicketPrice"])
        for flight in price_response.get_json()
    ]
    assert prices == sorted(prices, reverse=True)

    durations = [
        parse_duration(flight["TotalTravelTime"])
        for flight in time_response.get_json()
    ]
    assert durations == sorted(durations, reverse=True)


def test_sorting_endpoints_reject_unknown_order(test_client):
    response = test_client.get(
        "/all_flights/sorted_by_price/DXB/BKK?order=random",
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "order must be 'asc' or 'desc'"


def parse_duration(value):
    """Convert the string form of timedelta to a comparable timedelta."""
    from datetime import timedelta

    days = 0
    if "day" in value:
        day_part, value = value.split(", ", maxsplit=1)
        days = int(day_part.split()[0])

    hours, minutes, seconds = value.split(":")
    return timedelta(
        days=days,
        hours=int(hours),
        minutes=int(minutes),
        seconds=float(seconds),
    )
