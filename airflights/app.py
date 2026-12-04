# -*- coding:utf-8 -*-
"""Flask application module."""

from airflights.auxiliary_func import formatting_time
from airflights.comparison import compare_itineraries
from airflights.data_analysis import (
    get_all_flights,
    get_all_routes,
    get_flights_filtered_direction,
    get_flights_sorted_price,
    get_flights_sorted_time,
    get_optimal_route,
)
from airflights.itinerary_parser import DEFAULT_SEARCH_FILES, parse_itineraries
from flask import Flask, make_response, redirect, render_template, request
from flask_restful import Api, Resource

app = Flask(__name__.split('.')[0])
api = Api(app, default_mediatype='application/json')


class MainPage(Resource):
    """Represents a specific RESTful resource.

        Provides a 'get()' method for the HTTP GET method.
        RESTful resource: '/'.

    Args:
        Resource (class flask_restful.Resource):
            https://flask-restful.readthedocs.io/en/latest/api.html
    """

    def get(self):
        """Request a resource represented by a class.

        Returns:
            html: main page of web service.
        """
        headers = {'Content-Type': 'text/html'}
        return make_response(render_template('index.html'), 200, headers)


class Docs(Resource):
    """Represents a specific RESTful resource.

        Provides a 'get()' method for the HTTP GET method.
        RESTful resource: '/docs'.

    Args:
        Resource (class flask_restful.Resource):
            https://flask-restful.readthedocs.io/en/latest/api.html
    """

    def get(self):
        """Request a resource represented by a class.

            Redirects to the documentation page in Github.

        Returns:
            None.
        """
        return redirect('https://github.com/ramilabd/airflights')


class Flights(Resource):
    """Represents a specific RESTful resource.

        Provides a 'get()' method for the HTTP GET method.
        RESTful resource: '/all_flights'.

    Args:
        Resource (class flask_restful.Resource):
            https://flask-restful.readthedocs.io/en/latest/api.html
    """

    def get(self):
        """Request a resource represented by a class.

            Call the function 'get_all_flights'.
            In the received response, the 'formatting_time' function changes
            the time representation from datetime to a string.

        Returns:
            list: list of all flights.
        """
        return formatting_time(get_all_flights()), 200


class Routes(Resource):
    """Represents a specific RESTful resource.

        Provides a 'get()' method for the HTTP GET method.
        RESTful resource: '/all_routes'.

    Args:
        Resource (class flask_restful.Resource):
            https://flask-restful.readthedocs.io/en/latest/api.html
    """

    def get(self):
        """Request a resource represented by a class.

            Call the function 'get_all_routes'.

        Returns:
            list: list of routes, each route is represented by a dictionary
            of the form {'Source': ..., 'Transfer': ..., 'Destination': ...}.
        """
        return get_all_routes(), 200


class Direction(Resource):
    """Represents a specific RESTful resource.

        Provides a 'get()' method for the HTTP GET method.
        RESTful resource:
        '/all_flights/sorted_by_direction/<source>/<destination>'

    Args:
        Resource (class flask_restful.Resource):
            https://flask-restful.readthedocs.io/en/latest/api.html
    """

    def get(self, source, destination):
        """Request a resource represented by a class.

            Calls the 'get_flights_filtered_direction' function.
            In the received response, the 'formatting_time' function changes
            the time representation from datetime to a string.
            Parameters "source" and "destination" passed to the
            function "get_flights_filtered_direction".

        Args:
            source (str): name of the departure airport.
            destination (str): name of the arrival airport.

        Returns:
            list: list of flights.
        """
        flights = get_all_flights()
        airports = get_all_routes(return_set_airports=True, flights=flights)

        if source in airports and destination in airports:
            return formatting_time(get_flights_filtered_direction(
                source,
                destination,
                flights,
            )), 200
        return [], 404


class SortedPrice(Resource):
    """Represents a specific RESTful resource.

        Provides a 'get()' method for the HTTP GET method.
        RESTful resource:
        '/all_flights/sorted_by_price/<source>/<destination>'.

    Args:
        Resource (class flask_restful.Resource):
            https://flask-restful.readthedocs.io/en/latest/api.html
    """

    def get(self, source, destination):
        """Request a resource represented by a class.

            Calls the 'get_flights_sorted_price' function.
            In the received response, the 'formatting_time' function changes
            the time representation from datetime to a string.
            Parameters "source" and "destination" passed to the
            function "get_flights_filtered_direction".

        Args:
            source (str): name of the departure airport.
            destination (str): name of the arrival airport.

        Returns:
            list: list of flights.
        """
        flights = get_all_flights()
        airports = get_all_routes(return_set_airports=True, flights=flights)

        order = request.args.get("order", "asc").lower()
        if order not in {"asc", "desc"}:
            return {"error": "order must be 'asc' or 'desc'"}, 400

        if source in airports and destination in airports:
            return formatting_time(get_flights_sorted_price(
                get_flights_filtered_direction(
                    source,
                    destination,
                    flights,
                ),
                reverse=order == "desc",
            )), 200
        return [], 404


class SortedTime(Resource):
    """Represents a specific RESTful resource.

        Provides a 'get()' method for the HTTP GET method.
        RESTful resource:
        '/all_flights/sorted_by_time/<source>/<destination>'.

    Args:
        Resource (class flask_restful.Resource):
            https://flask-restful.readthedocs.io/en/latest/api.html
    """

    def get(self, source, destination):
        """Request a resource represented by a class.

            Calls the 'get_flights_sorted_time' function.
            In the received response, the 'formatting_time' function changes
            the time representation from datetime to a string.
            Parameters "source" and "destination" passed to the
            function "get_flights_filtered_direction".

        Args:
            source (str): name of the departure airport.
            destination (str): name of the arrival airport.

        Returns:
            list: list of flights.
        """
        flights = get_all_flights()
        airports = get_all_routes(return_set_airports=True, flights=flights)

        order = request.args.get("order", "asc").lower()
        if order not in {"asc", "desc"}:
            return {"error": "order must be 'asc' or 'desc'"}, 400

        if source in airports and destination in airports:
            return formatting_time(get_flights_sorted_time(
                get_flights_filtered_direction(
                    source,
                    destination,
                    flights,
                ),
                reverse=order == "desc",
            )), 200
        return [], 404


class OptimalRoutes(Resource):
    """Represents a specific RESTful resource.

        Provides a 'get()' method for the HTTP GET method.
        RESTful resource:
        '/all_flights/optimal_routes/<source>/<destination>'.

    Args:
        Resource (class flask_restful.Resource):
            https://flask-restful.readthedocs.io/en/latest/api.html
    """

    def get(self, source, destination):
        """Request a resource represented by a class.

            Calls the 'get_optimal_route' function.
            In the received response, the 'formatting_time' function changes
            the time representation from datetime to a string.
            Parameters "source" and "destination" passed to the
            function 'get_optimal_route'.

        Args:
            source (str): name of the departure airport.
            destination (str): name of the arrival airport.

        Returns:
            list: list of optimal flights.
        """
        flights = get_all_flights()
        airports = get_all_routes(return_set_airports=True, flights=flights)

        if source in airports and destination in airports:
            return formatting_time(
                get_optimal_route(source, destination, flights=flights),
            ), 200
        return [], 404




class SearchComparison(Resource):
    """Compare the two partner search responses supplied with the project."""

    def get(self):
        before = parse_itineraries(DEFAULT_SEARCH_FILES["round_trip"])
        after = parse_itineraries(DEFAULT_SEARCH_FILES["one_way"])
        return compare_itineraries(before, after), 200


api.add_resource(MainPage, '/', endpoint='mainpage')
api.add_resource(Docs, '/docs', endpoint='docs')
api.add_resource(Flights, '/all_flights', endpoint='flights')
api.add_resource(Routes, '/all_routes', endpoint='routes')
api.add_resource(SearchComparison, '/compare_searches', endpoint='comparison')
api.add_resource(
    Direction,
    '/all_flights/sorted_by_direction/<source>/<destination>',
    endpoint='direction',
)
api.add_resource(
    SortedPrice,
    '/all_flights/sorted_by_price/<source>/<destination>',
    endpoint='sortedprice',
)
api.add_resource(
    SortedTime,
    '/all_flights/sorted_by_time/<source>/<destination>',
    endpoint='sortedtime',
)
api.add_resource(
    OptimalRoutes,
    '/all_flights/optimal_routes/<source>/<destination>',
    endpoint='optimalroutes',
)


if __name__ == '__main__':
    app.run()
