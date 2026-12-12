# surveyorGIS (sGIS) PostgreSQL database ERD

This diagram documents the **actual foreign-key constraints** in the supplied PostgreSQL catalog output. All nine application tables are included. PostGIS-managed `spatial_ref_sys`, `geometry_columns`, and `geography_columns` are omitted from the main diagram because they are extension infrastructure, not application relationships.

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
    contacts o|--o{ jobs : "folder_contact_id"
    jobs ||--o{ job_contacts : "job_id"
    contacts ||--o{ job_contacts : "contact_id"
    jobs ||--o{ job_lines : "job_id"
    line_features ||--o{ job_lines : "line_id"
    jobs ||--o{ job_parcels : "job_id"
    parcels ||--o{ job_parcels : "parcel_id"
    jobs o|--o{ abutters : "job_id nullable"
    parcels o|--o{ abutters : "parcel_id nullable"
```

## Relationship notes

- `job_contacts`, `job_lines`, and `job_parcels` are many-to-many junction tables, each with a composite primary key.
- `jobs.folder_contact_id` is nullable and references `contacts.contact_id`.
- `abutters.job_id` and `abutters.parcel_id` are nullable foreign keys to `jobs.job_id` and `parcels.gid` respectively. A unique constraint covers `(job_id, parcel_id)`; PostgreSQL permits multiple null-containing pairs under ordinary unique semantics.
- `job_contacts.is_client` is separate from `contact_role`. A partial unique index on `(job_id) WHERE is_client = true` permits at most one client-designated contact per job.
- `supplementals` has no declared foreign-key relationships in the supplied output.
- All three spatial polygon tables (`jobs`, `parcels`, `abutters`) use `geometry(MultiPolygon,26919)`; `line_features` uses `geometry(MultiLineString,26919)`.
- The Mermaid `PK`, `FK`, and `UK` tags reflect declared constraints. Field types are abbreviated for diagram readability. The relationship symbols reflect nullable vs non-nullable foreign keys, not observed row counts.

## Constraint highlights

- `jobs.job_number` and `contacts.contact_name` are unique.
- `abutters` has a unique constraint on `(job_id, parcel_id)`.
- `line_features.feature_type` is constrained to `road`, `utility`, or `easement`; geometry must be valid and nonempty.
- `supplementals.supp_number` is unique, and `supp_type` has an enumerated check constraint.

## GitHub usage

Commit this file as `docs/brs-database-schema.md`. GitHub renders the Mermaid ERD in Markdown. Keep `brs-database-schema.mmd` alongside it for editing.
