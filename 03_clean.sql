-- Adım 3: trips_raw tablosundan geçerli yolculukları seçip trips_clean tablosunu oluşturur.
-- Çalıştırma: psql -d nyc_taxi -v ON_ERROR_STOP=1 -f 03_clean.sql

BEGIN;

DROP TABLE IF EXISTS trips_clean;

CREATE TABLE trips_clean AS
SELECT *
FROM trips_raw
WHERE pickup_at >= '2024-01-01'          -- Ocak 2024'ün ilk anı (dahil)
  AND pickup_at <  '2024-02-01'          -- Şubat'ın ilk anı (hariç)
  AND dropoff_at > pickup_at             -- bırakış alıştan sonra
  AND fare_amount > 0
  AND total_amount > 0
  AND trip_distance > 0
  AND trip_distance < 100
  AND passenger_count BETWEEN 1 AND 6;   -- NULL olanlar da elenir

COMMIT;

SELECT count(*) AS temiz_satir FROM trips_clean;
