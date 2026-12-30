
# Customer Schema Mismatch

## Symptoms
The customer ingestion pipeline fails during schema validation.
A required column such as customer_id is absent from the incoming CSV.

## Possible causes
The upstream source may have renamed, removed, or omitted a mandatory column.
A wrong file format or incorrect extraction mapping can also cause this error.

## Investigation
1. Review the pipeline failure event and recorded error code.
2. Compare the incoming CSV header with the expected columns:
   customer_id, customer_name, email.
3. Check recent source schema or mapping changes.
4. Determine whether downstream processing depends on the missing field.

## Recommended remediation
Coordinate with the source owner to restore the required schema or approve
a compatible transformation. Validate the corrected input and rerun the pipeline.

## Guardrail
Do not infer that a specific rename occurred without inspecting the source header.
Do not change the schema or rerun the pipeline without appropriate approval.
