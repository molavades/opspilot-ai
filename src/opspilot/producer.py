# Convert Python dictionaries into JSON.
import json

# Kafka producer implementation.
from confluent_kafka import Producer

from opspilot.config import (
    KAFKA_BOOTSTRAP_SERVERS,
    KAFKA_ADDRESS_FAMILY,
    PIPELINE_TOPIC
)

# Import our validated event schema.
from opspilot.events import PipelineEvent


# Create a configured Kafka producer.
def create_producer() -> Producer:

    return Producer({

        "bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS,

        # Use IPv4 instead of attempting IPv6 connections.
        "broker.address.family": KAFKA_ADDRESS_FAMILY,

        "enable.idempotence": True,

        "acks": "all",

        "delivery.timeout.ms": 10000
    })

# Generic function for publishing JSON to a Kafka topic.
def publish_json(
    producer: Producer,
    topic: str,
    key: str,
    payload: dict
) -> None:

    # Store the result returned by the delivery callback.
    delivery_results = []


    # Kafka calls this function when delivery finishes.
    def delivery_callback(error, message):

        delivery_results.append(error)

        if error is None:

            print(
                f"Published to {message.topic()} "
                f"partition={message.partition()} "
                f"offset={message.offset()}"
            )


    # Serialize and queue the message for transmission.
    producer.produce(

        topic=topic,

        # The message key helps determine its partition.
        key=key.encode("utf-8"),

        # Convert a Python dictionary to JSON bytes.
        value=json.dumps(payload).encode("utf-8"),

        # Receive final delivery notification.
        on_delivery=delivery_callback
    )


    # Wait for the queued message to finish delivery.
    remaining_messages = producer.flush(15)


    # A nonzero result means messages remain undelivered.
    if remaining_messages:

        raise RuntimeError(
            "Kafka delivery timed out; delivery outcome is uncertain"
        )


    # Do not report success if the broker rejected delivery.
    if not delivery_results or delivery_results[0] is not None:

        raise RuntimeError(
            f"Kafka delivery failed: {delivery_results}"
        )


# Publish a validated pipeline event.
def publish_event(
    producer: Producer,
    event: PipelineEvent
) -> None:

    publish_json(

        producer=producer,

        topic=PIPELINE_TOPIC,

        # Events from the same run use the same message key.
        key=str(event.run_id),

        # Convert UUIDs and timestamps to JSON-compatible values.
        payload=event.model_dump(mode="json")
    )