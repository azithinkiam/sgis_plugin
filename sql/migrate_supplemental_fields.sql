-- Back up first. Save or discard QGIS edits and close supplemental forms.
-- Run once on the existing public.supplementals table, then reload its fields.
-- Existing destination values must agree with legacy values; conflicts abort
-- the transaction. Ambiguous PLS/date text is never split automatically.
BEGIN;

ALTER TABLE public.supplementals
	ADD COLUMN IF NOT EXISTS job_purpose text,
	ADD COLUMN IF NOT EXISTS document_type text,
	ADD COLUMN IF NOT EXISTS map_purpose text,
	ADD COLUMN IF NOT EXISTS photo_purpose text,
	ADD COLUMN IF NOT EXISTS owner_name text,
	ADD COLUMN IF NOT EXISTS surveyor_name text,
	ADD COLUMN IF NOT EXISTS photographer text,
	ADD COLUMN IF NOT EXISTS pls_date date,
	ADD COLUMN IF NOT EXISTS title text,
	ADD COLUMN IF NOT EXISTS photo_date date,
	ADD COLUMN IF NOT EXISTS document_date date,
	ADD COLUMN IF NOT EXISTS map_number text,
	ADD COLUMN IF NOT EXISTS legacy_client_name text,
	ADD COLUMN IF NOT EXISTS legacy_author text,
	ADD COLUMN IF NOT EXISTS legacy_date_requested date,
	ADD COLUMN IF NOT EXISTS legacy_date_recorded date,
	ADD COLUMN IF NOT EXISTS legacy_planbook_page text,
	ADD COLUMN sgis_unique_fields_migration_v1 boolean NOT NULL DEFAULT true;

DO $migration$
BEGIN
	IF EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'public.supplementals'::regclass
			   AND attname = 'sPerimeter' AND attnum > 0 AND NOT attisdropped)
	   AND NOT EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'public.supplementals'::regclass
					   AND attname = 'perimeter' AND attnum > 0 AND NOT attisdropped) THEN
		ALTER TABLE public.supplementals RENAME COLUMN "sPerimeter" TO perimeter;
	ELSIF NOT EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'public.supplementals'::regclass
					  AND attname = 'perimeter' AND attnum > 0 AND NOT attisdropped)
	   OR EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'public.supplementals'::regclass
				  AND attname = 'sPerimeter' AND attnum > 0 AND NOT attisdropped) THEN
		RAISE EXCEPTION 'Expected exactly one of sPerimeter or perimeter; inspect the schema';
	END IF;
END
$migration$;

DO $conflicts$
DECLARE
	conflict record;
BEGIN
	SELECT s.sid, v.field_name INTO conflict
	FROM public.supplementals AS s
	CROSS JOIN LATERAL (VALUES
		('job_purpose', s.job_purpose::text, CASE WHEN s.supp_type IN ('R','P','M','K','B','F') THEN s."jobSubtype"::text END),
		('document_type', s.document_type::text, CASE WHEN s.supp_type = 'D' THEN s.document_subtype::text END),
		('map_purpose', s.map_purpose::text, CASE WHEN s.supp_type IN ('H','M','Q') THEN s.map_subtype::text END),
		('photo_purpose', s.photo_purpose::text, CASE WHEN s.supp_type = 'R' THEN s.map_subtype::text END),
		('owner_name', s.owner_name::text, CASE WHEN s.supp_type = 'D' THEN s.client_name::text END),
		('surveyor_name', s.surveyor_name::text, CASE WHEN s.supp_type IN ('K','B','F') THEN s.folder_type::text END),
		('photographer', s.photographer::text, CASE WHEN s.supp_type = 'R' THEN s.author::text END),
		('title', s.title::text, CASE WHEN s.supp_type IN ('P','H') THEN s.folder_type::text WHEN s.supp_type = 'Q' THEN s.client_name::text END),
		('photo_date', s.photo_date::text, CASE WHEN s.supp_type = 'R' THEN s.date_requested::text END),
		('document_date', s.document_date::text, CASE WHEN s.supp_type IN ('D','P','H','T','M','Q') THEN s.date_recorded::text END),
		('map_number', s.map_number::text, CASE WHEN s.supp_type IN ('T','M') THEN s.planbook_page::text END),
		('legacy_client_name', s.legacy_client_name::text, s.client_name::text),
		('legacy_author', s.legacy_author::text, s.author::text),
		('legacy_date_requested', s.legacy_date_requested::text, s.date_requested::text),
		('legacy_date_recorded', s.legacy_date_recorded::text, s.date_recorded::text),
		('legacy_planbook_page', s.legacy_planbook_page::text, s.planbook_page::text)
	) AS v(field_name, target_value, source_value)
	WHERE v.target_value IS NOT NULL AND v.source_value IS NOT NULL
	  AND v.target_value IS DISTINCT FROM v.source_value
	LIMIT 1;
	IF FOUND THEN
		RAISE EXCEPTION 'Migration conflict for supplemental sid %, field %. Review both values before retrying.',
			conflict.sid, conflict.field_name;
	END IF;
END
$conflicts$;

UPDATE public.supplementals SET
	job_purpose = COALESCE(job_purpose, CASE WHEN supp_type IN ('R','P','M','K','B','F') THEN "jobSubtype" END),
	document_type = COALESCE(document_type, CASE WHEN supp_type = 'D' THEN document_subtype END),
	map_purpose = COALESCE(map_purpose, CASE WHEN supp_type IN ('H','M','Q') THEN map_subtype END),
	photo_purpose = COALESCE(photo_purpose, CASE WHEN supp_type = 'R' THEN map_subtype END),
	owner_name = COALESCE(owner_name, CASE WHEN supp_type = 'D' THEN client_name END),
	surveyor_name = COALESCE(surveyor_name, CASE WHEN supp_type IN ('K','B','F') THEN folder_type END),
	photographer = COALESCE(photographer, CASE WHEN supp_type = 'R' THEN author END),
	title = COALESCE(title, CASE WHEN supp_type IN ('P','H') THEN folder_type WHEN supp_type = 'Q' THEN client_name END),
	photo_date = COALESCE(photo_date, CASE WHEN supp_type = 'R' THEN date_requested END),
	document_date = COALESCE(document_date, CASE WHEN supp_type IN ('D','P','H','T','M','Q') THEN date_recorded END),
	map_number = COALESCE(map_number, CASE WHEN supp_type IN ('T','M') THEN planbook_page END),
	legacy_client_name = COALESCE(legacy_client_name, client_name),
	legacy_author = COALESCE(legacy_author, author),
	legacy_date_requested = COALESCE(legacy_date_requested, date_requested),
	legacy_date_recorded = COALESCE(legacy_date_recorded, date_recorded),
	legacy_planbook_page = COALESCE(legacy_planbook_page, planbook_page);

-- Clear only the old meanings that were copied above. The legacy snapshots
-- retain their original values even if a record previously changed type.
UPDATE public.supplementals SET
	client_name = CASE WHEN supp_type IN ('D','Q') THEN NULL ELSE client_name END,
	author = CASE WHEN supp_type = 'R' THEN NULL ELSE author END,
	date_requested = CASE WHEN supp_type = 'R' THEN NULL ELSE date_requested END,
	date_recorded = CASE WHEN supp_type IN ('D','P','H','T','M','Q') THEN NULL ELSE date_recorded END,
	planbook_page = CASE WHEN supp_type IN ('T','M') THEN NULL ELSE planbook_page END;

COMMIT;
