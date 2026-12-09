# Change log — submission review

## Data Engineering and SQL

- Added `packed_at` to the generated `Orders` schema and ERD. Existing synthetic history keeps `packed_at = NULL` because no packing event time exists in the source data; new prototype orders populate it when marked packed.
- Enforced one return per `OrderItems` row with a unique `Returns.order_item_id` key and a safe startup migration for older databases.
- Reworked Q3, Q8 and dashboard revenue calculations to include delivered orders only.
- Defined Return Rate as returned delivered order-item lines divided by all delivered order-item lines. The project does not store partial returned quantity, so the metric is not an individual-unit return rate.
- Updated the KPI dashboard and SQL results to use the corrected definitions.

## Process and scope consistency

- Rebuilt BPMN collaboration figures with separate Customer, Qazaq Republic and Courier pools; sequence flows remain inside the company pool and message flows connect participants.
- Updated Value Chain and architecture diagrams to remove unsupported exchange claims and to show email/SMS, payment and courier APIs as future integrations.
- Clarified that low-stock warnings are in-app, customer notifications are manual/outside the prototype, and backup is manager-triggered/manual.
- Updated README and validation notes with implemented-vs-planned scope.

## Business Case

- Recalculated recoverable cancelled-order revenue from the simulated order-item data.
- Applied an explicit 30% illustrative contribution margin to recovered sales rather than treating recovered revenue as profit.
- Excluded the previous unsupported stockout/lost-sales estimate from the benefit total.
- Added a human-readable summary and sensitivity scenarios. Labour, margin, cancellation recovery and project cost assumptions still require company confirmation.

## Packaging and checks

- Added NumPy, pandas, Matplotlib and scikit-learn to `requirements.txt`, plus `httpx` for API tests.
- Updated the data generator to create the `AuditLog` table as well as the eight business tables.
- Rebuilt generated SQL results, forecast outputs and figures.
- Verified Python compilation, JavaScript syntax, API smoke tests, order cancellation stock restoration, return uniqueness, and migration of the original database schema.
- The source archive was left unchanged. The final report and presentation were not included in the supplied ZIP and therefore could not be updated here.
