from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import close_old_connections, connections


def run_concurrent(*jobs):

    barrier = Barrier(len(jobs))

    def worker(job):

        close_old_connections()

        try:
            barrier.wait(timeout=15)

            return job()

        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=len(jobs)) as executor:

        futures = [
            executor.submit(worker, job)
            for job in jobs
        ]

        return [
            future.result(timeout=90)
            for future in futures
        ]
