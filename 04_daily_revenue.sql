-- Adım 4: trips_clean tablosundan günlük özet (daily_revenue) oluşturur.
-- Çalıştırma: psql -d nyc_taxi -v ON_ERROR_STOP=1 -f 04_daily_revenue.sql

BEGIN;

DROP TABLE IF EXISTS daily_revenue;

CREATE TABLE daily_revenue (
    day        date PRIMARY KEY,         -- her gün yalnızca bir kez
    trips      integer        NOT NULL,
    revenue    numeric(14, 2) NOT NULL,
    avg_miles  numeric(6, 2)  NOT NULL
);

INSERT INTO daily_revenue (day, trips, revenue, avg_miles)
SELECT
    pickup_at::date                       AS day,
    count(*)                              AS trips,
    sum(total_amount)                     AS revenue,
    round(avg(trip_distance)::numeric, 2) AS avg_miles
FROM trips_clean
GROUP BY pickup_at::date;

COMMIT;

SELECT * FROM daily_revenue ORDER BY day;
