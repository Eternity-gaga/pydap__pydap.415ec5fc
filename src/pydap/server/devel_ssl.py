import multiprocessing
import sys
import time
import warnings

import requests
from werkzeug.serving import run_simple

from ..handlers.lib import BaseHandler
from ..wsgi.ssf import ServerSideFunctions
from .devel import DefaultDataset, LocalTestServer


def run_simple_server(
    application=BaseHandler(DefaultDataset), port=8000, ssl_context=None
):
    application = ServerSideFunctions(application)

    def app_check_for_shutdown(environ, start_response):
        if environ["PATH_INFO"].endswith("shutdown"):
            shutdown_server(environ)
            return shutdown_application(environ, start_response)
        else:
            return application(environ, start_response)

    run_simple("0.0.0.0", port, app_check_for_shutdown, ssl_context=ssl_context)


def shutdown_server(environ):
    pass
    # if 'werkzeug.server.shutdown' not in environ:
    #    raise RuntimeError('Not running the development server')
    # environ['werkzeug.server.shutdown']()


def shutdown_application(environ, start_response):
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [b"Server is shutting down."]


class LocalTestServerSSL(LocalTestServer):
    """
    Simple server instance that can be used to test pydap.
    Relies on multiprocessing and is usually slow (it has to
    start and shutdown which typically takes ~2 sec).

    Usage:
    >>> import numpy as np
    >>> from pydap.handlers.lib import BaseHandler
    >>> from pydap.model import DatasetType, BaseType
    >>> DefaultDataset = DatasetType("Default")
    >>> DefaultDataset["byte"] = BaseType("byte", np.arange(5, dtype="B"))
    >>> DefaultDataset["string"] = BaseType("string", np.array(["one", "two"]))
    >>> DefaultDataset["short"] = BaseType("short", np.array(1, dtype="h"))
    >>> DefaultDataset
    <DatasetType with children 'byte', 'string', 'short'>

    As an instance:
    >>> from pydap.client import open_url
    >>> application = BaseHandler(DefaultDataset)
    >>> with LocalTestServerSSL(application) as server:
    ...     dataset = open_url("http://localhost:%s" % server.port)


    Or by managing connection and deconnection:
    >>> server = LocalTestServerSSL(application)
    >>> server.start()
    >>> dataset = open_url("http://localhost:%s" % server.port)
    >>> dataset
    <DatasetType with children 'byte', 'string', 'short'>
    >>> print(dataset['byte'].data[:])
    [0 1 2 3 4]
    >>> print(dataset['string'].data[:])
    [b'one' b'two']
    >>> print(dataset['short'].data[:])
    1
    >>> server.shutdown()
    """

    def __init__(self, application=BaseHandler(DefaultDataset), port=None,
        wait=0.5, polling=0.01, as_process=False, ssl_context=None):
        super().__init__(application, port, wait, polling, as_process)
        self.ssl_context = ssl_context
        self._process = None

    @property
    def url(self):
        """Return the server URL with HTTPS protocol."""
        return "https://localhost:%s" % self.port

    def start(self):
        """Start the server in a separate process."""
        self._process = multiprocessing.Process(
            target=run_simple_server,
            args=(self.application, self.port, self.ssl_context)
        )
        self._process.start()
        time.sleep(self.wait)

    def shutdown(self):
        """Shutdown the server process."""
        if self._process is not None:
            try:
                requests.get("http://localhost:%s/shutdown" % self.port)
            except:
                pass
            self._process.terminate()
            self._process.join()
            self._process = None
