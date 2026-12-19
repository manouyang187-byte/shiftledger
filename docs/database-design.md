# SQLite data model

[Schema source](../database/db.py) · [Write path](../database/work_service.py) · [Queries](../database/calc_service.py)

```mermaid
erDiagram
    salary ||--o{ punch_record : prices
    punch_record ||--o{ punch_subsidy : contains
    subsidy_template ||--o{ punch_subsidy : classifies
    salary {
        INTEGER id PK
        TEXT name
        TEXT salary_type
        REAL hourly_rate
        INTEGER hidden
        INTEGER sort_order
    }
    punch_record {
        INTEGER id PK
        TEXT work_date UK
        INTEGER salary_id FK
        REAL hours
        TEXT remark
        INTEGER settled
    }
    punch_subsidy {
        INTEGER id PK
        INTEGER punch_id FK
        INTEGER subsidy_id FK
        REAL amount
    }
    subsidy_template {
        INTEGER id PK
        TEXT name
        TEXT subsidy_type
        REAL default_amount
        INTEGER hidden
        INTEGER sort_order
    }
```

## What survives an edit?

| Action | Result |
| --- | --- |
| Save the same date twice | A unique date identifies one daily record. The second save replaces its details. |
| Change an adjustment default | Existing detail amounts remain stored on the day. |
| Change a rate or adjustment type | Reports use the current rate and classification, including for settled entries. |
| Hide a template | Its row remains available for historical references. |
| Delete a day | SQLite cascades the deletion to its detail rows. |

The connection helper enables foreign keys on each connection. ISO dates support chronological comparisons as text. Initialization creates indexes on work date and the detail table's parent ID. The unique date constraint also indexes the date, so the separate date index is a candidate for review.

The database stores monetary amounts as REAL. A future version could define a rounding policy, store amounts in integer minor units and snapshot the rate and adjustment type at entry time.
