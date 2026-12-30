# Provides access to operating system environment variables.
import os

# PostgreSQL database driver.
import psycopg

# Loads environment variables from the .env file.
from dotenv import load_dotenv


# Load configuration into the process environment.
load_dotenv()

# Kafka connection address for Python running on Windows.
KAFKA_BOOTSTRAP_SERVERS = os.getenv(
    "KAFKA_BOOTSTRAP_SERVERS",
    "127.0.0.1:9092"
)

# Restrict Kafka connections to the configured IP address family.
KAFKA_ADDRESS_FAMILY = os.getenv(
    "KAFKA_ADDRESS_FAMILY",
    "v4"
)

# Kafka consumer group name.
KAFKA_GROUP_ID = os.getenv(
    "KAFKA_GROUP_ID",
    "opspilot-ingestor-v1"
)


# Kafka topic names.
PIPELINE_TOPIC = "pipeline.events"
DLQ_TOPIC = "pipeline.dlq"


# Reusable function for connecting to PostgreSQL.
def get_db_connection():

    return psycopg.connect(

        # Host address of the database.
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),

        # Environment variables are strings, so convert to int.
        port=int(os.getenv("POSTGRES_PORT", "5433")),

        # Required database name.
        dbname=os.environ["POSTGRES_DB"],

        # Required database username.
        user=os.environ["POSTGRES_USER"],

        # Required database password.
        password=os.environ["POSTGRES_PASSWORD"],

        # Stop trying if the connection takes too long.
        connect_timeout=5
    )


# Run this block only when the module is executed directly.
if __name__ == "__main__":

    # Open the PostgreSQL connection.
    with get_db_connection() as conn:

        # Create a cursor for executing SQL.
        with conn.cursor() as cur:

            # Lightweight connection test.
            cur.execute("SELECT 1")

            # Retrieve the query result.
            result = cur.fetchone()

            print("Database connection successful:", result)