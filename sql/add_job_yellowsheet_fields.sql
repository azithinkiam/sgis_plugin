-- PostgreSQL. Back up the database and save or discard QGIS edits first.
-- Apply add_job_folder_label_fields.sql first. Review existing column types,
-- permissions and any legacy job-level contact data before running.
-- Adds nullable columns only; existing values are not copied or overwritten.
-- Contact details belong to the primary contact, not public.jobs.
BEGIN;

DO $$
DECLARE
	required record;
BEGIN
	FOR required IN
		SELECT * FROM (VALUES
			('jobs', 'job_id'), ('jobs', 'job_number'),
			('jobs', 'folder_contact_id'), ('jobs', 'folder_type'),
			('jobs', 'job_type'), ('jobs', 'job_subtype'), ('jobs', 'date_due'),
			('jobs', 'locus_addr'), ('jobs', 'town'), ('jobs', 'map_bk_lot'),
			('contacts', 'contact_id'), ('contacts', 'contact_name'),
			('contacts', 'phone'), ('contacts', 'email'), ('contacts', 'contact_role'),
			('job_contacts', 'job_id'), ('job_contacts', 'contact_id'),
			('job_contacts', 'is_client'), ('job_contacts', 'contact_role')
		) AS fields(table_name, column_name)
	LOOP
		IF NOT EXISTS (
			SELECT 1 FROM information_schema.columns
			WHERE table_schema = 'public'
			  AND table_name = required.table_name
			  AND column_name = required.column_name
		) THEN
			RAISE EXCEPTION 'Missing prerequisite public.%.%; apply the folder-label migration and check the current jobs/contact schema first',
				required.table_name, required.column_name;
		END IF;
	END LOOP;
END $$;

ALTER TABLE public.jobs
	ADD COLUMN IF NOT EXISTS rev_no text,
	ADD COLUMN IF NOT EXISTS lowtide boolean,
	ADD COLUMN IF NOT EXISTS lowtide_hrs text,
	ADD COLUMN IF NOT EXISTS zdistrict text,
	ADD COLUMN IF NOT EXISTS date_recorded date,
	ADD COLUMN IF NOT EXISTS recorded_by text,
	ADD COLUMN IF NOT EXISTS planbook_page text,
	ADD COLUMN IF NOT EXISTS job_desc text;

ALTER TABLE public.contacts
	ADD COLUMN IF NOT EXISTS contact_addr text,
	ADD COLUMN IF NOT EXISTS phone_mobile text,
	ADD COLUMN IF NOT EXISTS phone_home text,
	ADD COLUMN IF NOT EXISTS phone_work text,
	ADD COLUMN IF NOT EXISTS extension text,
	ADD COLUMN IF NOT EXISTS email_secondary text;

-- date_due replaces date_requested in the output; no date_requested is added.
-- Folder/client names come from contacts through jobs.folder_contact_id and
-- job_contacts.is_client. Primary email/phone use contacts.email/phone.
-- Rate cells remain blank, as before; no unused rate columns are added.
-- IF NOT EXISTS does not change or validate types of existing columns.
COMMIT;
