import math
import re
import weakref
from time import time

import dateutil.parser

from onc.modules._Messages import (
    setup_logger,
)

from ._util import _formatDuration


# Handles data multi-page downloads (scalardata, rawdata, archivefiles)
class _MultiPage:
    def __init__(self, parent: object):
        self.parent = weakref.ref(parent)
        self.result = None
        self._log = setup_logger("onc.multi", self._config("verbosity") or "INFO")

    def _config(self, key):
        p = self.parent()
        if p is None:
            return None
        if hasattr(p, "_config"):
            return p._config(key)
        return getattr(p, key, None)

    def getAllPages(self, service: str, url: str, filters: dict):
        """
        Requests all pages from the service, with the url and filters
        Multiple pages will be downloaded until completed

        Returns
        -------
        dict
            Service response with concatenated data for all pages obtained.
        """
        # pop archivefiles extension
        extension = None
        if service.startswith("archivefile") and "extension" in filters:
            extension = filters["extension"]
            del filters["extension"]

        # download first page
        start = time()
        response, responseTime = self._doPageRequest(url, filters, service, extension)

        if isinstance(response, dict):
            rNext = response["next"]

            if rNext is not None:
                self._log.info(
                    "The requested data quantity is greater than the supplied "
                    "row limit and will be downloaded over multiple requests."
                )

                pageCount = 1
                pageEstimate = self._estimatePages(response, service)
                if pageEstimate > 0:
                    # Exclude the first page when calculating the time estimation
                    timeEstimate = _formatDuration((pageEstimate - 1) * responseTime)
                    self._log.info(
                        f"Download time for page {pageCount}: {round(responseTime, 2)} seconds"
                    )
                    self._log.info(
                        f"Est. number of pages remaining for download: {pageEstimate - 1}"
                    )
                    self._log.info(
                        f"Est. number of seconds to download remaining data: {timeEstimate}"
                    )

                # keep downloading pages until next is None
                while rNext is not None:
                    pageCount += 1
                    rowCount = self._rowCount(response, service)

                    self._log.info(
                        f"   Submitting request for page {pageCount} ({rowCount} samples)..."
                    )

                    nextResponse, nextTime = self._doPageRequest(
                        url, rNext["parameters"], service, extension
                    )
                    rNext = nextResponse["next"]

                    # concatenate new data obtained
                    self._catenateData(response, nextResponse, service)

                totalTime = _formatDuration(time() - start)

                self._log.info(
                    f"   Downloaded {self._rowCount(response, service):d} total samples in {totalTime}."
                )
                response["next"] = None

        return response

    def _doPageRequest(
        self, url: str, filters: dict, service: str, extension: str = None
    ):
        """
        Wraps the _doRequest method
        Performs additional processing of the response for certain services

        Parameters
        ----------
        url : str
            API endpoint URL.
        filters : dict
            Filters for the request.
        service : str
            Name of the service (e.g. archivefile).
        extension : str, optional
            Only provide for archivefiles filtering.

        Returns
        -------
        tuple
            (jsonResponse, duration)
        """
        if service.startswith("archivefile"):
            response, duration = self.parent()._doRequest(url, filters, getTime=True)
            response = self.parent()._filterByExtension(response, extension)
        else:
            response, duration = self.parent()._doRequest(url, filters, getTime=True)

        return response, duration

    def _catenateData(self, response: object, nextResponse: object, service: str):
        """
        Concatenates the data results from nextResponse into response
        Compatible with the row structure of different services
        """
        if service.startswith("scalardata"):
            # Index accumulated sensors by their unique code.
            # sensor: {"sensorCode": "clock", "data": {"sampleTimes": [...], ...}, ...}
            # sensors: {"clock": <sensor>, ...}
            sensors = {}
            for sensor in response["sensorData"]:
                sensors[sensor["sensorCode"]] = sensor

            # Sensors can appear or disappear between pages.
            for nextSensor in nextResponse["sensorData"]:
                # nextSensor has the same structure as sensor, from the next page.
                sensorCode = nextSensor["sensorCode"]
                # sensorData is the accumulated sensor dict, or None if it is new.
                sensorData = sensors.get(sensorCode)
                if sensorData is None:
                    # Preserve new sensors and make them available for later matches.
                    response["sensorData"].append(nextSensor)
                    sensors[sensorCode] = nextSensor
                    continue

                data = sensorData["data"]
                nextData = nextSensor["data"]
                if not isinstance(data, list):
                    # Array format: {"sampleTimes": [...], "values": [...], "qaqcFlags": [...]}
                    for key in data:
                        data[key] += nextData[key]
                else:
                    # Object format: [{"sampleTime": "...", "value": 0.0, "qaqcFlag": 1}, ...]
                    data.extend(nextData)
                sensorData["actualSamples"] += nextSensor["actualSamples"]

        elif service.startswith("rawdata"):
            data = response["data"]
            nextData = nextResponse["data"]
            if not isinstance(data, list):
                # Array format stores each field in a separate list.
                for key in data:
                    data[key] += nextData[key]
            else:
                # Object format stores whole readings in a single list.
                data.extend(nextData)

        elif service.startswith("archivefile"):
            response["files"] += nextResponse["files"]

    def _estimatePages(self, response: object, service: str):
        """
        Estimate the number of pages the request will require.

        It is calculated from the first page's response and its duration.

        Parameters
        ----------
        responseTime : float
            Request duration in seconds.
        """
        # timespan covered by the data in the response
        pageTimespan = self._responseTimespan(response, service)
        if pageTimespan == 0:
            return 0

        # total timespan to cover in the next parameter excluding the first page
        totalBegin = dateutil.parser.parse(
            response["next"]["parameters"]["dateFrom"], ignoretz=True
        )
        totalEnd = dateutil.parser.parse(
            response["next"]["parameters"]["dateTo"], ignoretz=True
        )
        totalTimespan = totalEnd - totalBegin

        # handle cases of very small timeframes
        pageSeconds = max(pageTimespan.total_seconds(), 1)
        totalSeconds = totalTimespan.total_seconds()

        # plus one for the first page
        return math.ceil(totalSeconds / pageSeconds) + 1

    def _rowCount(self, response, service: str):
        """
        Returns the number of records in the response
        """
        if service.startswith("scalardata"):
            data = response["sensorData"][0]["data"]
            if not isinstance(data, list):
                # Default array format: {"sampleTimes": ["...", ...], "values": [...], "qaqcFlags": [...]}
                return len(data["sampleTimes"])
            else:
                # Object format: [{"sampleTime": "...", "value": 0.0, "qaqcFlag": 1}, ...]
                return len(data)

        elif service.startswith("rawdata"):
            data = response["data"]
            if not isinstance(data, list):
                # Default array format: {"times": ["...", ...], "readings": [...], "lineTypes": [...]}
                return len(data["times"])
            else:
                # Object format: [{"sampleTime": "...", "rawData": "...", "lineType": "..."}, ...]
                return len(data)

        elif service.startswith("archivefile"):
            return len(response["files"])

        return 0

    def _responseTimespan(self, response, service: str):
        """
        Determines the timespan the data in the response covers
        Returns a timedelta object
        """
        # grab the first and last sample times

        if service.startswith("scalardata"):
            data = response["sensorData"][0]["data"]
            if not isinstance(data, list):
                # Default array format: {"sampleTimes": ["...", ...], "values": [...], "qaqcFlags": [...]}
                first = data["sampleTimes"][0]
                last = data["sampleTimes"][-1]
            else:
                # Object format: [{"sampleTime": "...", "value": 0.0, "qaqcFlag": 1}, ...]
                first = data[0]["sampleTime"]
                last = data[-1]["sampleTime"]

        elif service.startswith("rawdata"):
            data = response["data"]
            if not isinstance(data, list):
                # Default array format: {"times": ["...", ...], "readings": [...], "lineTypes": [...]}
                first = data["times"][0]
                last = data["times"][-1]
            else:
                # Object format: [{"sampleTime": "...", "rawData": "...", "lineType": "..."}, ...]
                first = data[0]["sampleTime"]
                last = data[-1]["sampleTime"]

        elif service.startswith("archivefile"):
            row0 = response["files"][0]
            if isinstance(row0, str):
                regExp = r"\d{8}T\d{6}\.\d{3}Z"
                reFirst = re.search(regExp, response["files"][0])
                reLast = re.search(regExp, response["files"][-1])
                first = reFirst.group()
                last = reLast.group()
                if (
                    reFirst is None
                    or reLast is None
                    or reFirst.group() == reLast.group()
                ):
                    return 0
            else:
                first = response["files"][0]["dateFrom"]
                last = response["files"][-1]["dateFrom"]

        # compute the timedelta
        dateFirst = dateutil.parser.parse(first)
        dateLast = dateutil.parser.parse(last)
        return dateLast - dateFirst
