"""Adım 1: NYC TLC Parquet dosyasını DuckDB ile CSV'ye aktarır."""

import duckdb

PARQUET = "yellow_tripdata_2024-01.parquet"
CSV = "trips_raw.csv"

# COPY (sorgu) TO dosya: sorgunun sonucunu doğrudan dosyaya yazar.
# HEADER: ilk satıra sütun adlarını koyar. NULL değerler boş alan olarak yazılır.
duckdb.sql(f"COPY (SELECT * FROM '{PARQUET}') TO '{CSV}' (HEADER, DELIMITER ',')")

# Kontrol: CSV'yi geri okuyup satır sayısını Parquet ile karşılaştır.
parquet_rows = duckdb.sql(f"SELECT count(*) FROM '{PARQUET}'").fetchall()[0][0]
csv_rows = duckdb.sql(f"SELECT count(*) FROM '{CSV}'").fetchall()[0][0]

print(f"Parquet: {parquet_rows:,} satır")
print(f"CSV:     {csv_rows:,} satır")

if parquet_rows != csv_rows:
    raise SystemExit("HATA: satır sayıları eşleşmiyor!")
print("Tamam: satır sayıları eşleşiyor.")
