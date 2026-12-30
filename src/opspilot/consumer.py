# Generate unique identifiers for incidents and jobs.
from uuid import uuid4

# Import the Kafka consumer and exception class.
from confluent_kafka import Consumer, KafkaException

# Handle invalid Pydantic events.
from pydantic import ValidationError

# Convert Python objects to PostgreSQL JSONB values.
from psycopg.types.json import Jsonb

# Import application configuration.
from opspilot.config import (
    get_db_connection,
    KAFKA_BOOTSTRAP_SERVERS,
    KAFKA_ADDRESS_FAMILY,
    KAFKA_GROUP_ID,
    PIPELINE_TOPIC,
    DLQ_TOPIC
)

# Import the event validation model.
from opspilot.events import PipelineEvent

# Import functions used to publish dead-letter events.
from opspilot.producer import create_producer, publish_json


# Persist one validated event and any related incident.
def persist_event(event: PipelineEvent) -> str:

    # All database changes share one transaction.
    with get_db_connection() as conn:

        with conn.cursor() as cur:

            # Store the original event.
            cur.execute(
                """
                INSERT INTO pipeline_events (
                    event_id,
                    run_id,
                    pipeline_id,
                    event_type,
                    event_time,
                    payload
                )
                VALUES (%s, %s, %s, %s, %s, %s)

                ON CONFLICT (event_id) DO NOTHING

                RETURNING event_id
                """,
                (
                    event.event_id,
                    event.run_id,
                    event.pipeline_id,
                    event.event_type,
                    event.timestamp,
                    Jsonb(event.model_dump(mode="json"))
                )
            )


            # Retrieve the inserted event ID.
            inserted_event = cur.fetchone()


            # No returned row means the event already exists.
            if inserted_event is None:

                return f"Duplicate event skipped: {event.event_id}"


            # Successful and started events need no incident.
            if event.event_type != "pipeline.failed":

                return f"Event stored: {event.event_type}"


            # Generate a unique incident ID.
            incident_id = uuid4()


            # Create an incident for this failed run.
            cur.execute(
                """
                INSERT INTO incidents (
                    incident_id,
                    run_id,
                    failure_event_id,
                    pipeline_id,
                    error_code,
                    error_message
                )
                VALUES (%s, %s, %s, %s, %s, %s)

                ON CONFLICT (run_id) DO NOTHING

                RETURNING incident_id
                """,
                (
                    incident_id,
                    event.run_id,
                    event.event_id,
                    event.pipeline_id,
                    event.error_code,
                    event.error_message
                )
            )


            # Check whether an incident was newly created.
            inserted_incident = cur.fetchone()


            # A run should not create multiple incidents.
            if inserted_incident is None:

                return "Incident already exists for this run"


            # Queue an investigation for the future AI worker.
            cur.execute(
                """
                INSERT INTO investigation_jobs (
                    job_id,
                    incident_id
                )
                VALUES (%s, %s)
                """,
                (
                    uuid4(),
                    incident_id
                )
            )


            return (
                f"Incident created: {incident_id}; "
                "investigation job queued"
            )


# Publish a reference to a malformed Kafka record.
def send_to_dlq(producer, message, reason: str) -> None:

    # Build a stable identifier for the source Kafka record.
    source_key = (
        f"{message.topic()}:"
        f"{message.partition()}:"
        f"{message.offset()}"
    )


    # Publish metadata about the rejected event.
    publish_json(

        producer=producer,

        topic=DLQ_TOPIC,

        key=source_key,

        payload={
            "source_topic": message.topic(),
            "partition": message.partition(),
            "offset": message.offset(),
            "reason": reason
        }
    )


# Commit the offset only after processing succeeds.
def commit_offset(consumer, message) -> None:

    # Synchronously commit the next offset for this partition.
    partitions = consumer.commit(
        message=message,
        asynchronous=False
    )

    # Check for any partition-level commit failures.
    for partition in partitions or []:

        if partition.error is not None:

            raise KafkaException(partition.error)


# Start the continuously running Kafka consumer.
def run_consumer() -> None:

    # Configure the consumer instance.
    consumer = Consumer({

        "bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS,

        "broker.address.family": KAFKA_ADDRESS_FAMILY,

        # Identify consumers belonging to our application.
        "group.id": KAFKA_GROUP_ID,

        # Read from the beginning if no committed offset exists.
        "auto.offset.reset": "earliest",

        # Do not acknowledge events automatically.
        "enable.auto.commit": False,

        # Manage offsets explicitly.
        "enable.auto.offset.store": False
    })


    # Create a producer for dead-letter events.
    dlq_producer = create_producer()


    # Subscribe to the application topic.
    consumer.subscribe([PIPELINE_TOPIC])

    print(f"Listening to Kafka topic: {PIPELINE_TOPIC}")


    try:

        # Keep the service running continuously.
        while True:

            # Wait up to one second for an incoming message.
            message = consumer.poll(1.0)


            # Continue waiting if Kafka has no new message.
            if message is None:

                continue


            # Do not silently ignore broker or consumer errors.
            if message.error():

                raise KafkaException(message.error())


            # Validate the raw Kafka message.
            try:

                event = PipelineEvent.model_validate_json(
                    message.value()
                )


            # Route malformed records to the dead-letter topic.
            except ValidationError:

                send_to_dlq(
                    dlq_producer,
                    message,
                    "INVALID_EVENT_SCHEMA"
                )

                commit_offset(consumer, message)

                print("Invalid event sent to dead-letter topic")

                continue


            # Verify that the message key matches the pipeline run.
            if message.key() != str(event.run_id).encode("utf-8"):

                send_to_dlq(
                    dlq_producer,
                    message,
                    "INVALID_MESSAGE_KEY"
                )

                commit_offset(consumer, message)

                continue


            # Save the event in PostgreSQL.
            result = persist_event(event)


            # The database transaction has committed successfully.
            # Only now do we commit the Kafka offset.
            commit_offset(consumer, message)

            print(result)


    # Allow the developer to stop the consumer with Ctrl+C.
    except KeyboardInterrupt:

        print("Consumer stopped by user")


    # Always release Kafka resources.
    finally:

        consumer.close()


# Start the consumer when the module is executed.
if __name__ == "__main__":

    run_consumer()