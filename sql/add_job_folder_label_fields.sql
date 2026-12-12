-- Back up the database before applying. Save or discard QGIS edits first.
-- Review public.jobs and public.contacts, their permissions, and any existing
-- columns of these names before running. Existing rows are not populated.
-- If both subtype columns exist, reconcile them before running this script.
BEGIN;

DO $$
BEGIN
	IF EXISTS (SELECT 1 FROM pg_catalog.pg_attribute
			   WHERE attrelid = 'public.jobs'::regclass AND attname = 'jobSubtype'
				 AND attnum > 0 AND NOT attisdropped) THEN
		IF EXISTS (SELECT 1 FROM pg_catalog.pg_attribute
				   WHERE attrelid = 'public.jobs'::regclass AND attname = 'job_subtype'
					 AND attnum > 0 AND NOT attisdropped) THEN
			RAISE EXCEPTION 'Both public.jobs."jobSubtype" and job_subtype exist; reconcile them before continuing';
		END IF;
		ALTER TABLE public.jobs RENAME COLUMN "jobSubtype" TO job_subtype;
	END IF;
END $$;

ALTER TABLE public.jobs
	ADD COLUMN IF NOT EXISTS folder_type text,
	ADD COLUMN IF NOT EXISTS job_type text,
	ADD COLUMN IF NOT EXISTS job_subtype text,
	ADD COLUMN IF NOT EXISTS date_due date;

DO $$
DECLARE
	contact_type text;
	folder_type_oid oid;
	contact_type_oid oid;
BEGIN
	SELECT a.atttypid, pg_catalog.format_type(a.atttypid, a.atttypmod)
	  INTO contact_type_oid, contact_type
	  FROM pg_catalog.pg_attribute a
	 WHERE a.attrelid = 'public.contacts'::regclass
	   AND a.attname = 'contact_id' AND a.attnum > 0 AND NOT a.attisdropped;
	IF contact_type IS NULL THEN
		RAISE EXCEPTION 'public.contacts.contact_id is missing';
	END IF;

	SELECT a.atttypid INTO folder_type_oid
	  FROM pg_catalog.pg_attribute a
	 WHERE a.attrelid = 'public.jobs'::regclass
	   AND a.attname = 'folder_contact_id' AND a.attnum > 0 AND NOT a.attisdropped;
	IF folder_type_oid IS NULL THEN
		EXECUTE format('ALTER TABLE public.jobs ADD COLUMN folder_contact_id %s', contact_type);
	ELSIF folder_type_oid <> contact_type_oid THEN
		RAISE EXCEPTION 'public.jobs.folder_contact_id has a different type from public.contacts.contact_id';
	END IF;

	IF NOT EXISTS (
		SELECT 1 FROM pg_catalog.pg_constraint c
		JOIN pg_catalog.pg_attribute src ON src.attrelid = c.conrelid AND src.attnum = c.conkey[1]
		JOIN pg_catalog.pg_attribute dst ON dst.attrelid = c.confrelid AND dst.attnum = c.confkey[1]
		WHERE c.contype = 'f' AND c.conrelid = 'public.jobs'::regclass
		  AND c.confrelid = 'public.contacts'::regclass
		  AND cardinality(c.conkey) = 1 AND cardinality(c.confkey) = 1
		  AND src.attname = 'folder_contact_id' AND dst.attname = 'contact_id'
	) THEN
		ALTER TABLE public.jobs ADD CONSTRAINT jobs_folder_contact_id_fkey
			FOREIGN KEY (folder_contact_id) REFERENCES public.contacts (contact_id);
	END IF;
END $$;

COMMIT;
