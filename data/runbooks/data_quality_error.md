
# Mandatory Field Data Quality Failure

## Symptoms
A customer record violates a mandatory-value validation rule.

## Possible causes
The customer_id is non-positive, or customer_name or email is blank.

## Investigation
1. Review the failure event and referenced row number.
2. Check the mandatory fields against documented validation rules.
3. Determine whether this is an isolated record or a source-wide issue.

## Recommended remediation
Coordinate correction with the data owner and validate the source again.

## Guardrail
Do not invent customer information or bypass mandatory validation rules.
