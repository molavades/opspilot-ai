# Read CSV files using Python's standard library.
import csv

# Read command-line arguments.
import argparse

# Work with filesystem paths.
from pathlib import Path

# Generate unique pipeline run IDs.
from uuid import uuid4

# Catch PostgreSQL-specific exceptions.
import psycopg

# Import database connection function.
from opspilot.config import get_db_connection

# Import event creation.
from opspilot.events import create_event

# Import Kafka functions.
from opspilot.producer import (
    create_producer,
    publish_event
)


# Define the pipeline name.
PIPELINE_ID = "customer_ingestion"


# Define columns required by the destination schema.
REQUIRED_COLUMNS = {
    "customer_id",
    "customer_name",
    "email"
}


# Define a custom exception for known pipeline failures.
class PipelineFailure(Exception):

    def __init__(self, code: str, message: str):

        # Initialize the standard Python exception.
        super().__init__(message)

        # Save a machine-readable error code.
        self.code = code


# Extract and transform customer records.
def extract_customers(file_path: Path) -> list[tuple]:

    # Store the transformed records.
    customers = []

    # Open the CSV file safely.
    with file_path.open(
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        # Read each row as a dictionary.
        reader = csv.DictReader(file)

        # Identify the columns supplied by the source.
        actual_columns = set(reader.fieldnames or [])

        # Identify missing required columns.
        missing_columns = REQUIRED_COLUMNS - actual_columns


        # Stop the pipeline if required columns are absent.
        if missing_columns:

            raise PipelineFailure(

                "SCHEMA_MISMATCH",

                "Missing required columns: "
                + ", ".join(sorted(missing_columns))
            )


        # Process every row in the source file.
        for row_number, row in enumerate(reader, start=2):

            # Validate and transform the customer ID.
            try:

                customer_id = int(row["customer_id"])

            except (TypeError, ValueError):

                raise PipelineFailure(
                    "INVALID_CUSTOMER_ID",
                    f"Invalid customer ID at row {row_number}"
                ) from None


            # Normalize whitespace.
            customer_name = (row["customer_name"] or "").strip()

            # Normalize whitespace and email casing.
            email = (row["email"] or "").strip().lower()


            # Validate mandatory values.
            if customer_id <= 0 or not customer_name or not email:

                raise PipelineFailure(
                    "DATA_QUALITY_ERROR",
                    f"Invalid mandatory value at row {row_number}"
                )


            # Store the transformed row as a tuple.
            customers.append(
                (customer_id, customer_name, email)
            )


    # Reject an empty source file.
    if not customers:

        raise PipelineFailure(
            "EMPTY_SOURCE",
            "Source file contains no customer records"
        )


    return customers


# Load the transformed records into PostgreSQL.
def load_customers(customers: list[tuple]) -> int:

    # Open a database connection and transaction.
    with get_db_connection() as conn:

        # Create a database cursor.
        with conn.cursor() as cur:

            # Insert or update each customer.
            cur.executemany(
                """
                INSERT INTO customers (
                    customer_id,
                    customer_name,
                    email
                )
                VALUES (%s, %s, %s)

                ON CONFLICT (customer_id)

                DO UPDATE SET
                    customer_name = EXCLUDED.customer_name,
                    email = EXCLUDED.email,
                    updated_at = NOW()
                """,

                customers
            )


    # Return the number of processed rows.
    return len(customers)


# Orchestrate one complete execution of the ETL pipeline.
def run_pipeline(file_path: Path) -> int:

    # Generate an identifier for this pipeline execution.
    run_id = uuid4()

    # Initialize the Kafka producer.
    producer = create_producer()

    print(f"Starting pipeline: {PIPELINE_ID}")
    print(f"Run ID: {run_id}")


    # Publish the pipeline start event.
    publish_event(

        producer,

        create_event(
            run_id=run_id,
            pipeline_id=PIPELINE_ID,
            event_type="pipeline.started"
        )
    )


    # Execute the business data processing.
    try:

        customers = extract_customers(file_path)

        row_count = load_customers(customers)


    # Handle known validation failures.
    except PipelineFailure as error:

        error_code = error.code
        error_message = str(error)


    # Handle a missing source file.
    except FileNotFoundError:

        error_code = "SOURCE_NOT_FOUND"
        error_message = "The source CSV file does not exist"


    # Handle database-related failures.
    except psycopg.Error:

        error_code = "DATABASE_ERROR"
        error_message = "PostgreSQL operation failed"


    # Handle other unexpected application failures.
    except Exception as error:

        error_code = "UNEXPECTED_ERROR"
        error_message = f"Unexpected {type(error).__name__}"


    # Execute only if the try block succeeded.
    else:

        # Publish success after the database transaction commits.
        publish_event(

            producer,

            create_event(
                run_id=run_id,
                pipeline_id=PIPELINE_ID,
                event_type="pipeline.succeeded",
                row_count=row_count
            )
        )

        print(f"Pipeline succeeded. Rows processed: {row_count}")

        # Zero represents a successful process exit.
        return 0


    # This block is reached when the ETL fails.
    publish_event(

        producer,

        create_event(
            run_id=run_id,
            pipeline_id=PIPELINE_ID,
            event_type="pipeline.failed",
            error_code=error_code,
            error_message=error_message
        )
    )

    print(f"Pipeline failed: {error_code}")
    print(error_message)

    # Nonzero exit code indicates pipeline failure.
    return 1


# Parse command-line arguments.
def main() -> int:

    parser = argparse.ArgumentParser(
        description="Run the customer ETL pipeline"
    )

    # Require a path to the source CSV file.
    parser.add_argument(
        "--file",
        required=True,
        type=Path
    )

    args = parser.parse_args()

    return run_pipeline(args.file)


# Execute the application when this module is run directly.
if __name__ == "__main__":

    raise SystemExit(main())
