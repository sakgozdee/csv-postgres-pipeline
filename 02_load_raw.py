"""Adım 2: trips_raw tablosunu oluşturur ve CSV'yi COPY ile Postgres'e yükler."""

import psycopg

CSV = "trips_raw.csv"
EXPECTED_ROWS = 2_964_624
CHUNK_SIZE = 1024 * 1024  # 1 MB

CREATE_TABLE = """
CREATE TABLE trips_raw (
    vendor_id              integer,
    pickup_at              timestamp,
    dropoff_at             timestamp,
    passenger_count        integer,
    trip_distance          double precision,
    ratecode_id            integer,
    store_and_fwd_flag     text,
    pu_location_id         integer,
    do_location_id         integer,
    payment_type           integer,
    fare_amount            numeric(10, 2),
    extra                  numeric(10, 2),
    mta_tax                numeric(10, 2),
    tip_amount             numeric(10, 2),
    tolls_amount           numeric(10, 2),
    improvement_surcharge  numeric(10, 2),
    total_amount           numeric(10, 2),
    congestion_surcharge   numeric(10, 2),
    airport_fee            numeric(10, 2)
)
"""

# HEADER true: ilk satır sütun adlarıdır, atla. Sütunlar SIRAYLA eşleşir.
COPY_SQL = "COPY trips_raw FROM STDIN WITH (FORMAT csv, HEADER true)"

# Şifre yok: yerel bağlantıda Linux kullanıcı adıyla giriyoruz (peer).
# "with" bloğu hatasız biterse COMMIT, hata olursa ROLLBACK yapılır.
with psycopg.connect("dbname=nyc_taxi") as conn:
    with conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS trips_raw")
        cur.execute(CREATE_TABLE)

        # Dosyayı 1 MB'lık parçalarla oku; tamamını belleğe alma.
        with open(CSV, "rb") as f, cur.copy(COPY_SQL) as copy:
            while chunk := f.read(CHUNK_SIZE):
                copy.write(chunk)

        cur.execute("SELECT count(*) FROM trips_raw")
        rows = cur.fetchone()[0]
        print(f"trips_raw: {rows:,} satır")

        if rows != EXPECTED_ROWS:
            raise SystemExit(f"HATA: {EXPECTED_ROWS:,} satır bekleniyordu!")

print("Tamam: yükleme doğrulandı ve kaydedildi.")
