import logging
from collections import Counter
from time import perf_counter

from django.db import connection

logger = logging.getLogger("gamevault")


class QueryLog:
    """Summarise SQL activity without logging parameters, text, tokens or passwords."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        counts = Counter()

        def collect(execute, sql, params, many, context):
            result = execute(sql, params, many, context)
            operation = sql.lstrip().split(None, 1)[0].upper()
            if operation in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                counts[operation] += 1
            return result

        start = perf_counter()
        with connection.execute_wrapper(collect):
            response = self.get_response(request)
        route = getattr(request.resolver_match, "view_name", "-")
        logger.info("%s %s -> %s | SQL %s | %.0f ms", request.method, route,
                    response.status_code, " ".join(f"{k}={v}" for k, v in counts.items()) or "0",
                    (perf_counter() - start) * 1000)
        return response
