# CSV → Postgres Pipeline: NYC Sarı Taksi Verisi

New York'un Ocak 2024 sarı taksi yolculuklarını (yaklaşık 3 milyon satır) PostgreSQL'e yükleyen, temizleyen ve günlük gelir tablosuna dönüştüren bir veri hattı.

**Araçlar:** Python 3.14 · DuckDB 2.0 · psycopg 3 · PostgreSQL 18 · Ubuntu 26.04 (WSL)

## Akış

```
yellow_tripdata_2024-01.parquet
        │  01_export_csv.py        DuckDB ile dışa aktarma
        ▼
trips_raw.csv
        │  02_load_raw.py          psycopg 3 + COPY
        ▼
trips_raw        2.964.624 satır   ham veri, 19 tipli sütun
        │  03_clean.sql            geçerlilik kuralları
        ▼
trips_clean      2.723.655 satır
        │  04_daily_revenue.sql    günlük özet
        ▼
daily_revenue    31 satır          birincil anahtar: day
```

## Sonuçlar

| Kontrol | Sonuç |
|---|---|
| Ham satır | 2.964.624 |
| Temiz satır | 2.723.655 |
| Elenen satır | 240.969 (%8,1) |
| Gün sayısı | 31 |
| Temiz verideki toplam gelir | 74.641.100,35 $ |

`daily_revenue` içindeki yolculuk ve gelir toplamları `trips_clean` ile birebir aynıdır.

Öne çıkanlar:

- **En yüksek gelir:** 25 Ocak Perşembe, 2.828.982,09 $
- **En çok yolculuk:** 27 Ocak Cumartesi, 102.258 yolculuk
- **En sakin gün:** 7 Ocak Pazar, 62.400 yolculuk ve 1.799.832,45 $

`daily_revenue` tablosundan örnek:

| day | trips | revenue | avg_miles |
|---|---:|---:|---:|
| 2024-01-01 | 67405 | 2103959.32 | 4.32 |
| 2024-01-02 | 70481 | 2180186.92 | 4.18 |
| 2024-01-03 | 77439 | 2266572.92 | 3.81 |

## Temizlik kuralları

Bir yolculuğun `trips_clean` tablosuna girmesi için bütün kuralları sağlaması gerekir. Bir satır birden çok kurala takılabildiği için aşağıdaki sayıların toplamı, elenen satır sayısından büyüktür.

| Kural | Kurala uymayan satır |
|---|---:|
| `passenger_count` dolu olmalı | 140.162 |
| `trip_distance` > 0 | 60.371 |
| `fare_amount` > 0 | 38.341 |
| `total_amount` > 0 | 35.920 |
| `passenger_count` 1-6 arasında (dolu olanlarda) | 31.525 |
| Bırakış alıştan sonra | 870 |
| `trip_distance` < 100 | 59 |
| Alış Ocak 2024 içinde | 18 |

## Çalıştırma

Gerekenler: Ubuntu, Python 3 ve PostgreSQL. Proje Python 3.14 ve PostgreSQL 18 ile denendi.

**1. PostgreSQL'i ve veritabanını hazırlayın**

```bash
sudo apt install -y postgresql
sudo -u postgres createuser "$USER"
sudo -u postgres createdb -O "$USER" nyc_taxi
```

Bağlantı, Ubuntu'daki varsayılan *peer authentication* ile yapılır: Linux kullanıcı adınız veritabanı kullanıcı adınızla aynı olduğu için şifre gerekmez.

**2. Python ortamını kurun** (proje klasöründe)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**3. Veriyi indirin** (48 MB)

```bash
curl -O https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
```

**4. Adımları sırayla çalıştırın**

```bash
python 01_export_csv.py
python 02_load_raw.py
psql -d nyc_taxi -v ON_ERROR_STOP=1 -f 03_clean.sql
psql -d nyc_taxi -v ON_ERROR_STOP=1 -f 04_daily_revenue.sql
```

Adımlar tekrar çalıştırılabilir: her biri kendi çıktısını baştan oluşturur, veri iki kez yüklenmez.

## Tasarım kararları

- **`INSERT` yerine `COPY`:** CSV, Postgres'e 1 MB'lık parçalarla tek akışta gönderilir. 286 MB'lık dosya belleğe bütün olarak alınmaz.
- **Para için `numeric(10,2)`:** `double precision` ondalık sayıları yaklaşık saklar. Kaynakta hiçbir tutar iki ondalık basamağı aşmadığı için `numeric(10,2)` değerleri değiştirmez.
- **Ham ve temiz veri ayrı:** `trips_raw` olduğu gibi kalır. Kurallar değişirse temiz tablo yeniden üretilebilir.
- **Transaction:** Her tablo tek bir transaction içinde kurulur. Hata olursa yarım tablo kalmaz.

## Karşılaşılan sorunlar

- **DuckDB 2.0 değişikliği:** `duckdb.sql(...).fetchone()` bu sürümde hata veriyor. Yerine `fetchall()` kullanıldı ve paket sürümleri `requirements.txt` içinde sabitlendi.
- **Dosya adı içeriği garanti etmiyor:** Ocak 2024 dosyasında 2002, 2009, 2023 ve Şubat 2024 tarihli 18 satır çıktı. Tarih filtresi olmasaydı günlük tabloya fazladan günler girebilirdi.
- **Eksik değerler:** 140.162 satırda `passenger_count` ve dört sütun daha boş. `COPY` boş alanları `NULL` olarak yükledi. `BETWEEN 1 AND 6` koşulu `NULL` için doğru sonucu vermediğinden bu satırlar temiz tabloya girmedi.
- **`round()` tipi:** Postgres'te iki parametreli `round`, `double precision` ile çalışmıyor. Ortalama mesafe önce `numeric` tipine çevrildi.

## Bilinen sınırlar

- Yolculuk süresi için üst sınır yok. Temiz tabloda 1 saniyelik ve 6 günden uzun süren kayıtlar kaldı.
- Yolcu sayısı boş olan 140.162 yolculuk günlük gelire dahil değil. Bu nedenle sonuçlar, dosyadaki toplam gelirden düşüktür.
- Pipeline tek bir ay için yazıldı; dosya adı ve tarih aralığı kodda sabittir.

## Veri kaynağı

[NYC Taxi & Limousine Commission: TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Veri dosyaları boyutları nedeniyle depoya eklenmedi.
