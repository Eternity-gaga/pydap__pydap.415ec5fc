import math
import multiprocessing
import socket
import sys
import threading
import time
from wsgiref.simple_server import make_server

import numpy as np
from webob.exc import HTTPError
from webob.request import Request

from ..handlers.lib import BaseHandler
from ..model import BaseType, DatasetType
from ..net import get_response

DefaultDataset = DatasetType("Default")
DefaultDataset["byte"] = BaseType("byte", np.arange(5, dtype="B"))
DefaultDataset["string"] = BaseType("string", np.array(["one", "two"]))
DefaultDataset["short"] = BaseType("short", np.array(1, dtype="h"))


def get_open_port():
    # http://stackoverflow.com/questions/2838244/
    # get-open-tcp-port-in-python/2838309#2838309
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("", 0))
    s.listen(1)
    port = s.getsockname()[1]
    s.close()
    return port


def run_server_in_process(httpd, shutdown, **kwargs):
    _server = threading.Thread(target=httpd.serve_forever, kwargs=kwargs)
    _server.start()
    shutdown.wait()
    httpd.shutdown()
    _server.join()


class LocalTestServer(object):
    """
    Simple server instance that can be used to test pydap.
    Relies on threading and is usually slow (it has to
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
    >>> application = BaseHandler(DefaultDataset)
    >>> from pydap.client import open_url

    As an instance:
    >>> with LocalTestServer(application) as server:
    ...     dataset = open_url("http://localhost:%s" % server.port)
    ...     dataset
    ...     print(dataset['byte'].data[:])
    ...     print(dataset['string'].data[:])
    ...     print(dataset['short'].data[:])
    <DatasetType with children 'byte', 'string', 'short'>
    [0 1 2 3 4]
    [b'one' b'two']
    1

    Or by managing connection and deconnection:
    >>> server = LocalTestServer(application)
    >>> server.start()
    >>> dataset = open_url("http://localhost:%s" % server.port)
    >>> dataset
    <DatasetType with children 'byte', 'string', 'short'>
    >>> print(dataset['byte'].data[:])
    [0 1 2 3 4]
    >>> server.shutdown()
    """

    def __init__(self, application=BaseHandler(DefaultDataset), port=None,
        wait=0.5, polling=0.01, as_process=False):
        self.application = application
        self.port = port or get_open_port()
        self.wait = wait
        self.polling = polling
        self.as_process = as_process
        
        self._httpd = None
        self._shutdown = None
        self._server = None

    @property
    def url(self):
        return "http://localhost:%s" % self.port

    def start(self):
        self._httpd = make_server('', self.port, self.application)
        if self.as_process:
            self._shutdown = multiprocessing.Event()
            self._server = multiprocessing.Process(
                target=run_server_in_process,
                args=(self._httpd, self._shutdown))
        else:
            self._shutdown = threading.Event()
            self._server = threading.Thread(
                target=run_server_in_process,
                args=(self._httpd, self._shutdown))
        self._server.start()
        self.poll_server()

    def poll_server(self):
        start = time.time()
        while True:
            try:
                response = get_response(self.url)
                if response.status == 200:
                    break
            except:
                if time.time() - start > self.wait:
                    raise RuntimeError("Server did not start in time")
                time.sleep(self.polling)

    @property
    def port(self):
        if self._httpd is not None:
            return self._httpd.server_port
        return self._port

    def __enter__(self):
        self.start()
        return self

    def shutdown(self):
        if self._shutdown is not None:
            self._shutdown.set()
            if self._server is not None:
                self._server.join()
            self._httpd = None
            self._shutdown = None
            self._server = None

    def __exit__(self, *_):
        self.shutdown()
