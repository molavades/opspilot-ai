# Used to create timestamps in UTC.
from datetime import datetime, timezone

# Restricts values and supports typed return values.
from typing import Literal, Self

# Used to generate and validate unique identifiers.
from uuid import UUID, uuid4

# Pydantic classes for schema and business-rule validation.
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


# Define the only event types supported by our application.
EventType = Literal[
    "pipeline.started",
    "pipeline.succeeded",
    "pipeline.failed"
]


class PipelineEvent(BaseModel):

    # Reject fields that are not part of the schema.
    model_config = ConfigDict(extra="forbid")

    # Allow us to evolve the event contract in future versions.
    schema_version: Literal[1]

    # Unique identifier for each individual event.
    event_id: UUID

    # Shared identifier for events from one pipeline execution.
    run_id: UUID

    # Require a nonempty pipeline name.
    pipeline_id: str = Field(min_length=1, max_length=100)

    # Must be one of the three supported event types.
    event_type: EventType

    # Timestamp must include timezone information.
    timestamp: AwareDatetime

    # Optional fields used for failure events.
    error_code: str | None = Field(
        default=None,
        max_length=100
    )

    error_message: str | None = Field(
        default=None,
        max_length=512
    )

    # Number of rows processed; cannot be negative.
    row_count: int | None = Field(
        default=None,
        ge=0
    )


    # Run this validation after the individual fields are validated.
    @model_validator(mode="after")
    def validate_event(self) -> Self:

        if self.event_type == "pipeline.failed":

            # Failed events require error information.
            if not self.error_code or not self.error_message:

                raise ValueError(
                    "Failure events require an error code and message"
                )

        # Nonfailure events cannot contain error information.
        elif self.error_code is not None or self.error_message is not None:

            raise ValueError(
                "Only failure events can contain error information"
            )

        # Successful runs must report their processed row count.
        if self.event_type == "pipeline.succeeded":

            if self.row_count is None:

                raise ValueError(
                    "Successful events require row_count"
                )

        return self


# Factory function that creates new events with unique IDs.
def create_event(
    run_id: UUID,
    pipeline_id: str,
    event_type: EventType,
    error_code: str | None = None,
    error_message: str | None = None,
    row_count: int | None = None
) -> PipelineEvent:

    return PipelineEvent(

        schema_version=1,

        # Generate a new event identifier.
        event_id=uuid4(),

        run_id=run_id,
        pipeline_id=pipeline_id,
        event_type=event_type,

        # Use UTC to avoid timezone inconsistencies.
        timestamp=datetime.now(timezone.utc),

        error_code=error_code,
        error_message=error_message,
        row_count=row_count
    )


# Test the schema independently before connecting to Kafka.
if __name__ == "__main__":

    event = create_event(
        run_id=uuid4(),
        pipeline_id="customer_ingestion",
        event_type="pipeline.started"
    )

    # Convert the Pydantic object into readable JSON.
    print(event.model_dump_json(indent=2))