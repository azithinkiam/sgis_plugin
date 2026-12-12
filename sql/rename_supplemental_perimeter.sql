-- Back up the database before applying this migration. Save or discard QGIS
-- edits first, then reload the supplementals layer fields after it completes.
-- This renames the existing column without changing its values or units.
BEGIN;

DO $migration$
BEGIN
	IF to_regclass('public.supplementals') IS NULL THEN
		RAISE EXCEPTION 'public.supplementals does not exist';
	END IF;
	IF EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'public.supplementals'::regclass
			   AND attname = 'sPerimeter' AND attnum > 0 AND NOT attisdropped)
	   AND NOT EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'public.supplementals'::regclass
					   AND attname = 'perimeter' AND attnum > 0 AND NOT attisdropped) THEN
		ALTER TABLE public.supplementals RENAME COLUMN "sPerimeter" TO perimeter;
	ELSIF EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'public.supplementals'::regclass
				  AND attname = 'perimeter' AND attnum > 0 AND NOT attisdropped)
	   AND NOT EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'public.supplementals'::regclass
					   AND attname = 'sPerimeter' AND attnum > 0 AND NOT attisdropped) THEN
		RAISE NOTICE 'Supplementals perimeter column is already named perimeter';
	ELSE
		RAISE EXCEPTION 'Expected exactly one of sPerimeter or perimeter; inspect the schema before proceeding';
	END IF;
END
$migration$;

COMMIT;
