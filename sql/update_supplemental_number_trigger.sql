-- Review and back up the database before running.
-- This updates the existing numbering function after public.supplementals.job_number
-- has been renamed to supp_number. It does not rename columns or alter sequences.
-- Review other database functions, views and QGIS project styles for old references.
BEGIN;

DO $update$
DECLARE
	function_oid oid;
	function_definition text;
	updated_definition text;
BEGIN
	IF NOT EXISTS (
		SELECT 1 FROM pg_attribute
		WHERE attrelid = 'public.supplementals'::regclass
		  AND attname = 'supp_number' AND NOT attisdropped
	) THEN
		RAISE EXCEPTION 'public.supplementals.supp_number does not exist';
	END IF;

	SELECT t.tgfoid INTO function_oid
	FROM pg_trigger t
	JOIN pg_proc p ON p.oid = t.tgfoid
	JOIN pg_namespace n ON n.oid = p.pronamespace
	WHERE t.tgrelid = 'public.supplementals'::regclass
	  AND t.tgname = 'sgis_supplemental_number_trigger'
	  AND NOT t.tgisinternal
	  AND n.nspname = 'public'
	  AND p.proname = 'sgis_supplemental_number'
	  AND p.pronargs = 0;

	IF function_oid IS NULL THEN
		RAISE EXCEPTION 'Expected supplemental numbering trigger and function were not found';
	END IF;

	function_definition := pg_get_functiondef(function_oid);
	updated_definition := regexp_replace(
		function_definition, '\m(NEW|OLD)\.job_number\M', E'\\1.supp_number', 'gi');
	IF updated_definition ~* '\mjob_number\M' THEN
		RAISE EXCEPTION 'Numbering function contains additional job_number references; review it manually';
	END IF;
	IF updated_definition !~* '\m(NEW|OLD)\.supp_number\M' THEN
		RAISE EXCEPTION 'Numbering function does not reference the expected supplemental number field';
	END IF;
	IF updated_definition IS DISTINCT FROM function_definition THEN
		EXECUTE updated_definition;
		RAISE NOTICE 'Supplemental numbering function updated; sequence values were not changed';
	ELSE
		RAISE NOTICE 'Supplemental numbering function already references supp_number';
	END IF;
END
$update$;

COMMIT;
