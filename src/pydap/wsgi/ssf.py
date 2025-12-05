"""An implementation of server-side functions.

pydap implements DAP server-side functions throught a custom WSGI middleware.
This simplifies writing custom handlers, since they don't need to parse and
apply the function calls themselves.

"""

import ast
import operator
import re
from functools import reduce

import numpy as np
from pkg_resources import iter_entry_points
from webob import Request

from ..exceptions import ServerError
from ..handlers.lib import BaseHandler, apply_projection
from ..lib import fix_shorthand, load_from_entry_point_relative, walk
from ..model import DatasetType, SequenceType
from ..parsers import parse_ce

FUNCTION = re.compile(r"([^(]*)\((.*)\)")
RELOP = re.compile(r"(<=|<|>=|>|=~|=|!=)")


def load_functions():
    """Load all available functions from the system, returning a dictionary."""
    # Relative import of functions:
    package = "pydap"
    entry_points = "pydap.function"
    base_dict = dict(
        load_from_entry_point_relative(r, package)
        for r in iter_entry_points(entry_points)
        if r.module_name.startswith(package)
    )
    opts_dict = dict(
        (r.name, r.load())
        for r in iter_entry_points(entry_points)
        if not r.module_name.startswith(package)
    )
    base_dict.update(opts_dict)
    return base_dict


class ServerSideFunctions(object):
    """A WebOb based middleware for handling server-side function calls.

    The middleware works by removing function calls from the request,
    forwarding the request to pydap, and then applying the functions calls to
    the returned dataset.

    """

    def __init__(self, app, **kwargs):
        """Initialize the middleware with the WSGI application."""
        self.app = app
        self.kwargs = kwargs
        self.functions = load_functions()

    def __call__(self, environ, start_response):
        """Handle the incoming request and apply server-side functions."""
        req = Request(environ)
        try:
            # Parse the constraint expression
            if req.query_string:
                ce = parse_ce(req.query_string)
                projection, selection = ce
            else:
                projection, selection = [], None

            # Check for function calls in projection
            new_projection = []
            functions = []
            for token in projection:
                match = FUNCTION.match(token)
                if match:
                    functions.append(token)
                else:
                    new_projection.append(token)

            # If there are functions, modify the request
            if functions:
                # Create new query string without functions
                new_ce = (new_projection, selection)
                new_qs = str(new_ce)
                req.query_string = new_qs
                environ['QUERY_STRING'] = new_qs

            # Forward the request
            res = req.get_response(self.app)

            # Apply functions if needed
            if functions and res.status_code == 200:
                dataset = res.app_iter
                for function in functions:
                    dataset = eval_function(dataset, function, self.functions)
                res.app_iter = dataset

            return res(environ, start_response)
        except Exception as exc:
            raise ServerError(f"Error processing server-side functions: {exc}")


def eval_function(dataset, function, functions):
    """Evaluate a given function on a dataset.

    This function parses and evaluates a (possibly nested) function call,
    returning its result.

    """
    name, args = FUNCTION.match(function).groups()

    def tokenize(input):
        start = pos = count = 0
        for char in input:
            if char == "(":
                count += 1
            elif char == ")":
                count -= 1
            elif char == "," and count == 0:
                yield input[start:pos]
                start = pos + 1
            pos += 1
        yield input[start:]

    def parse(token):
        if FUNCTION.match(token):
            return eval_function(dataset, token, functions)
        else:
            try:
                names = re.sub(r"\[.*?\]", "", str(token)).split(".")
                return reduce(operator.getitem, [dataset] + names)
            except Exception:
                try:
                    return ast.literal_eval(token)
                except Exception:
                    return token

    args = map(parse, tokenize(args))
    func = functions[name]

    return func(dataset, *args)
