
# Invalid Customer Identifier

## Symptoms
The customer ingestion pipeline encounters a customer_id value that cannot
be converted to an integer.

## Possible causes
Non-numeric values, missing identifiers, or unexpected source formatting.

## Investigation
1. Review the error code and affected row number.
2. Inspect the source field using authorized access.
3. Compare the value with the expected integer data type.

## Recommended remediation
Correct the source record or apply an approved transformation rule.
Validate the corrected file before retrying ingestion.

## Guardrail
Do not fabricate missing identifiers or silently discard records.
