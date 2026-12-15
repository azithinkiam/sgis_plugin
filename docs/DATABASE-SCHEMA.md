# surveyorGIS (sGIS) PostgreSQL database ERD

This diagram documents the **actual foreign-key constraints** in the PostgreSQL catalog output. PostGIS-managed `spatial_ref_sys`, `geometry_columns`, and `geography_columns` are omitted from the main diagram because they are extension infrastructure, not application relationships.

```mermaid
erDiagram
    jobs {
        int job_id PK
        varchar_30 job_number UK
        geometry geom
        varchar_50 status
        text notes
        varchar_100 locus_addr
        varchar_100 state_id
        varchar_100 map_bk_lot
        varchar_100 town
        varchar_100 county
        varchar_50 state
        varchar_20 zip
        numeric area
        numeric perimeter
        varchar_100 object_type
        varchar_50 lat_lon
        text folder_type
        text job_type
        text job_subtype
        date date_due
        int folder_contact_id FK
        text rev_no
        boolean lowtide
        text lowtide_hrs
        text zdistrict
        date date_recorded
        text recorded_by
        text planbook_page
        text job_desc
    }
    job_status {
        int job_id PK,FK
        date start_date
        date is_there_a_deadline
        date date_file_closed
        boolean active
        text highlighted_col
        boolean drone
        boolean wetlands
        boolean schedule_chris
        boolean res_dept
        boolean field_work
        boolean cad
        boolean res_dept_2
        boolean chris_2nd_visit
        boolean cad_changes
        boolean review_by_nick
        boolean back_to_cad_or_research
        boolean nicholas_review_2
        boolean prelim_to_client
        boolean response_client
        boolean remove_prelim
        boolean invoicing
        boolean finalize_plan
        boolean close_case_gis
        boolean three_copies
        boolean file_w_registry
        timestamptz created_at
        timestamptz updated_at
    }
    contacts {
        int contact_id PK
        varchar_150 contact_name UK
        varchar_255 email
        varchar_50 phone
        varchar_100 contact_role
        text contact_addr
        text phone_mobile
        text phone_home
        text phone_work
        text extension
        text email_secondary
    }
    job_contacts {
        int job_id PK,FK
        int contact_id PK,FK
        boolean is_client
        varchar_50 contact_role
    }
    job_lines {
        int job_id PK,FK
        bigint line_id PK,FK
    }
    job_parcels {
        int job_id PK,FK
        int parcel_id PK,FK
    }
    line_features {
        bigint id PK
        text feature_type
        text name
        text subtype
        geometry geometry
    }
    abutters {
        int gid PK
        varchar_80 town
        varchar_80 county
        varchar_80 map_bk_lot
        varchar_999 own_street1
        varchar_254 referrer
        varchar_80 referrerj
        varchar_9999 owner1
        varchar_9999 addressee
        varchar_9999 locusaddress
        varchar_9999 own_street2
        varchar_9999 own_city
        varchar_99 own_state
        varchar_999 own_zip
        varchar_9999 formattedaddress
        varchar_9999 bookpage
        varchar_9999 rawdeeds
        geometry geom
        varchar ls_date
        int objectid
        text geocode
        varchar state_id
        varchar_1000 mailingaddress
        varchar_9999 source
        int job_id FK
        int parcel_id FK
    }
    parcels {
        int gid PK
        varchar_40 town
        varchar_15 county
        varchar_5 geocode
        varchar_30 state_id
        varchar_9999 map_bk_lot
        varchar_24 parent
        varchar_50 prop_loc
        numeric proplocnum
        varchar_24 type
        varchar_12 fmupdorg
        varchar_10 fmupdat
        varchar_12 fmsrcorg
        varchar_38 globalid
        varchar_254 created_by
        date created
        varchar_254 last_edited_by
        date last_edited
        varchar_2 cntycode
        geometry geom
        varchar_9999 locus_address
        varchar_9999 owner1
        varchar_9999 owner2
        varchar_9999 own_addr1
        varchar_9999 own_addr2
        varchar_9999 own_city
        varchar_9999 own_state
        varchar_9999 own_zip
        varchar_9999 addressee
        varchar_9999 mailing_address
        varchar_9999 rawdeeds
        varchar_9999 lot_size
        varchar_9999 land_value
        varchar_9999 bldg_value
        varchar_9999 source
        varchar_9999 Layer
        varchar_9999 zipcode
    }
    supplementals {
        bigint sid PK
        text supp_number UK
        text supp_type
        text rev_no
        date date_requested
        text job_type
        text design_type
        text map_type
        text obtained_from
        text job_desc
        text client_name
        text scale
        text pls_no
        text author
        text locus_addr
        text media
        text quality
        text color
        text town
        text county
        text state
        text lat_lon
        numeric perimeter
        numeric area
        text map_bk_lot
        text object_type
        date date_recorded
        text planbook_page
        text record_jurisdiction
        text record_office
        text recorded_by
        geometry geometry
        text job_purpose
        text document_type
        text map_purpose
        text photo_purpose
        text owner_name
        text surveyor_name
        text photographer
        date pls_date
        text title
        date photo_date
        date document_date
        text map_number
        text zipcode
    }
    supplemental_parcels {
        bigint supplemental_id PK,FK
        int parcel_id PK,FK
    }
    supplemental_lines {
        bigint supplemental_id PK,FK
        bigint line_id PK,FK
    }
    contacts o|--o{ jobs : "folder_contact_id"
    jobs ||--o| job_status : "job_id"
    jobs ||--o{ job_contacts : "job_id"
    contacts ||--o{ job_contacts : "contact_id"
    job_contacts o|--o{ jobs : "(job_id, folder_contact_id)"
    jobs ||--o{ job_lines : "job_id"
    line_features ||--o{ job_lines : "line_id"
    jobs ||--o{ job_parcels : "job_id"
    parcels ||--o{ job_parcels : "parcel_id"
    jobs o|--o{ abutters : "job_id nullable"
    parcels o|--o{ abutters : "parcel_id nullable"
    supplementals ||--o{ supplemental_parcels : "supplemental_id"
    parcels ||--o{ supplemental_parcels : "parcel_id"
    supplementals ||--o{ supplemental_lines : "supplemental_id"
    line_features ||--o{ supplemental_lines : "line_id"
```

## Relationship notes

- `job_status.job_id` is both the primary key and a foreign key to `jobs.job_id`, so each job has at most one status record. The job form's Status selector reads and edits `job_status.highlighted_col`, not the legacy `jobs.status` field. Load an unfiltered PostgreSQL `job_status` layer from the same schema and database as `jobs`. The selector offers only boolean (`bool`/`boolean`) tracker checkbox columns, excluding date fields such as `start_date`, `is_there_a_deadline`, and `date_file_closed`. There is no empty-status option in the dropdown. A null highlighted column displays no selection and is not changed on opening the form. Previously saved non-checkbox values remain visible as disabled entries until replaced; opening the form does not change them. Edit Job saves status changes when accepted and discards them on cancellation. It supports disabled transaction mode and automatic transaction groups; save or discard pending PostgreSQL changes before using automatic groups. Open but unmodified PostgreSQL edit sessions are allowed. Buffered groups are not supported. Other ways of opening the job form stage status edits in the `job_status` layer, which must be saved or discarded in QGIS separately. A missing status record is created using the layer's provider defaults when a column is selected. If saving status separately fails after the job is saved, the status edit session remains open for review.
- `job_contacts`, `job_lines`, `job_parcels`, `supplemental_parcels`, and `supplemental_lines` are many-to-many junction tables, each with a composite primary key.
- `jobs.folder_contact_id` is nullable and references `contacts.contact_id`, and is further constrained by a composite foreign key `(job_id, folder_contact_id)` referencing `job_contacts(job_id, contact_id)` so a job's folder contact must be linked to that job.
- `abutters.job_id` and `abutters.parcel_id` are nullable foreign keys to `jobs.job_id` and `parcels.gid` respectively. A unique constraint covers `(job_id, parcel_id)`, and a partial unique index `idx_abutters_job_null_parcel_unique` prevents duplicate manual abutter records when `parcel_id IS NULL`.
- `job_contacts.is_client` is separate from `contact_role`. A partial unique index on `(job_id) WHERE is_client = true` permits at most one client-designated contact per job.
- All four spatial polygon tables (`jobs`, `parcels`, `abutters`, `supplementals`) use `geometry(MultiPolygon,26919)`; `line_features` uses `geometry(MultiLineString,26919)`.
- The Mermaid `PK`, `FK`, and `UK` tags reflect declared constraints. Field types are abbreviated for diagram readability. The relationship symbols reflect nullable vs non-nullable foreign keys, not observed row counts.

## Constraint highlights

- `jobs.job_number`, `contacts.contact_name`, and `supplementals.supp_number` are unique.
- `jobs(job_id, folder_contact_id)` references `job_contacts(job_id, contact_id)` (`ON UPDATE CASCADE ON DELETE RESTRICT`).
- `abutters` enforces uniqueness on `(job_id, parcel_id)` and on `(job_id, COALESCE(map_bk_lot, ''), COALESCE(owner1, '')) WHERE parcel_id IS NULL`.
- `line_features.feature_type` is constrained to `road`, `utility`, or `easement`; `supplementals.supp_type` has an enumerated check constraint.
- All five spatial tables enforce valid, non-empty geometries via `CHECK` constraints (`chk_jobs_geom_valid`, `chk_abutters_geom_valid`, `chk_supplementals_geom_valid`, `chk_parcels_geom_valid`, and `line_features` geometry checks).

## GitHub usage

GitHub renders the Mermaid ERD in `docs/DATABASE-SCHEMA.md` natively in Markdown.
