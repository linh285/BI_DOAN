\set ON_ERROR_STOP on
\getenv loader ETL_PASSWORD
\getenv reader BI_PASSWORD
CREATE ROLE etl_runner LOGIN PASSWORD :'loader';
CREATE ROLE bi_reader LOGIN PASSWORD :'reader';
GRANT CREATE ON DATABASE yellow TO etl_runner;
SET ROLE etl_runner;
