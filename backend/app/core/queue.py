
import os

from redis import Redis
from rq import Queue

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0",
)

redis_connection = Redis.from_url(
    REDIS_URL,
    socket_connect_timeout=5,
    socket_timeout=5,
    health_check_interval=30,
)

dataset_queue = Queue(
    name="insightflow",
    connection=redis_connection,
    default_timeout=900,
)
