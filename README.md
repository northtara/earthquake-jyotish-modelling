# Earthquake Modeling with Jyotish Data

This project enriches earthquake data from USGS with Vedic astrology (Jyotish) calculations for research and analysis purposes.

## 📁 Project Structure

```
earthquake_modeling/
├── README.md                           # This file
├── 1_fetch_earthquake_data.py          # Step 1: Download earthquake data from USGS
├── 2_add_jyotish_data.py              # Step 2: Add astrological calculations
├── earthquakes_1900_2025_min0.csv     # Input: Raw earthquake data
└── earthquakes_with_jyotish.csv       # Output: Enriched data (generated)
```

## 🎯 Purpose

Combine precise astronomical/astrological data with seismic events to explore potential correlations between:
- Planetary positions and earthquake occurrence
- Panchanga elements (Tithi, Nakshatra, Yoga, Karana) and seismic activity
- Lagna (Ascendant) positions at earthquake locations
- Temporal patterns in Vedic time cycles

## 📊 Dataset Information

- **Source**: USGS Earthquake Catalog (ComCat/FDSN)
- **Time Range**: 1900-2025
- **Magnitude**: All earthquakes (min 0)
- **Total Records**: ~4.5 million events
- **Input Size**: ~763 MB
- **Output Size**: ~2-3 GB (with jyotish data)

## 🚀 Quick Start

### Prerequisites

```bash
pip install jyotishganit python-dateutil pytz timezonefinder
```

### Step 1: Fetch Earthquake Data (Optional - already done)

```bash
python 1_fetch_earthquake_data.py
```

This downloads earthquake data from USGS and creates `earthquakes_1900_2025_min0.csv`

**Features:**
- Year-by-year chunking to avoid 20k result limit
- Exponential backoff for rate limiting
- Automatic retry on errors
- Progress tracking

### Step 2: Add Jyotish Data

```bash
# For testing (first 500 rows):
python 2_add_jyotish_data.py --test

# For full processing:
python 2_add_jyotish_data.py

# Background processing (recommended):
nohup python 2_add_jyotish_data.py > processing.log 2>&1 &

# Monitor progress:
tail -f processing.log
```

**Processing Speed:**
- Local machine (10 cores): ~8 rows/sec = 6.5 days
- Cloud (64 cores): ~40-60 rows/sec = 1-2 days
- Estimated cost on AWS: $20-30

## 📋 Output Schema

### Original USGS Fields
- `id` - Unique earthquake identifier
- `time_iso` - UTC timestamp
- `time_epoch_ms` - Unix timestamp in milliseconds
- `latitude` - Decimal degrees
- `longitude` - Decimal degrees  
- `depth_km` - Depth in kilometers
- `magnitude` - Earthquake magnitude
- `mag_type` - Magnitude type (e.g., Mw, Ml)
- `place` - Location description
- `url` - USGS event URL

### Added Jyotish Fields

#### Panchanga (5 Limbs of Time)
- `tithi` - Lunar day (e.g., "Krishna Chaturthi")
- `nakshatra` - Moon's constellation (e.g., "Dhanishta")
- `yoga` - Sun-Moon combination (e.g., "Priti")
- `karana` - Half lunar day (e.g., "Balava")
- `vaara` - Weekday (e.g., "Thursday")

#### Lagna (Ascendant)
- `lagna_sign` - Zodiac sign (e.g., "Leo")
- `lagna_degrees` - Position within sign (0-30°)
- `lagna_nakshatra` - Constellation
- `lagna_pada` - Quarter (1-4)

#### Planetary Positions (9 Grahas)
For each planet (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu):
- `<planet>_sign` - Zodiac sign
- `<planet>_degrees` - Position within sign
- `<planet>_nakshatra` - Constellation
- `<planet>_pada` - Quarter
- `<planet>_house` - House position (1-12)
- `<planet>_motion` - direct/retrograde/stationary

#### Metadata
- `local_timezone` - IANA timezone (e.g., "Asia/Tokyo")
- `timezone_offset_hours` - UTC offset

**Total Columns:** ~75 fields per earthquake

## 🔬 Technical Details

### Astronomical Accuracy
- **Ephemeris**: NASA JPL DE421 
- **Ayanamsa**: True Chitra Paksha (Spica-based)
- **Reference Frame**: Sidereal zodiac
- **Coordinate Precision**: 4 decimal places (~40 arcseconds)

### Time Handling
1. Parse UTC time from USGS data
2. Find local timezone using coordinates (TimezoneFinder)
3. Convert to local time with DST awareness (pytz)
4. Calculate chart using local datetime + timezone offset
5. jyotishganit internally converts to UTC for ephemeris calculations

### Performance Optimizations
- ✅ Multiprocessing (all CPU cores)
- ✅ Batch processing (500 rows per batch)
- ✅ Pre-loaded ephemeris in workers
- ✅ Cached timezone lookups (LRU cache)
- ✅ Minimal object creation
- ✅ Resume capability (skip processed IDs)
- ✅ Fast-only calculations (no shadbala/divisional charts)

### Resume Capability
The script automatically:
- Loads already-processed earthquake IDs on startup
- Skips completed records
- Appends only new results
- Safe to stop/restart anytime

## 📈 Performance Benchmarks

| Configuration | Speed | Time for 4.5M | Cost |
|--------------|-------|---------------|------|
| Local (10 cores) | 8 rows/sec | 6.5 days | Free |
| AWS c7i.16xlarge (64 cores) | 40 rows/sec | 1.3 days | $80 |
| AWS c7i.16xlarge Spot | 40 rows/sec | 1.3 days | $24 |
| AWS c7i.24xlarge Spot | 60 rows/sec | 21 hours | $30 |

## 🧪 Testing

Before running on full dataset, test on a sample:

```bash
# Edit 2_add_jyotish_data.py and change:
# total_rows = len(rows_to_process)
# to:
# total_rows = min(1000, len(rows_to_process))  # Test with 1000 rows
```

This processes only 1000 rows to verify:
- Data quality
- Column structure
- No errors
- Performance metrics

## 🐛 Troubleshooting

### "Input file not found"
→ Run `1_fetch_earthquake_data.py` first

### Slow processing
→ Consider cloud processing (see CLOUD_PROCESSING_GUIDE.md)

### Memory errors
→ Script processes row-by-row, memory should be constant (~200MB)
→ If errors persist, reduce batch size in script

### Timezone errors for ocean earthquakes
→ Expected; script uses UTC for locations without timezone data

### Process killed/interrupted
→ Just restart script - it will resume from where it stopped

## 📊 Example Analysis Use Cases

1. **Frequency Analysis**: Earthquake count by Nakshatra, Tithi, or planetary positions
2. **Magnitude Correlation**: Average magnitude by astrological factors
3. **Temporal Patterns**: Cycles in Panchanga elements vs seismic activity
4. **Geographical Patterns**: Regional variations in correlations
5. **Planetary Aspects**: Angular relationships between planets at earthquake times

## 📚 Data Citation

If using this data for research, please cite:

**USGS Earthquake Catalog:**
```
United States Geological Survey Earthquake Hazards Program. 
Earthquake Catalog. https://earthquake.usgs.gov/
```

**Jyotishganit Library:**
```
jyotishganit: High-precision Vedic astrology calculations in Python.
https://github.com/northtara/jyotishganit
```

**Skyfield (Ephemeris):**
```
Rhodes, B. (2019). Skyfield: High precision research-grade positions 
for planets and Earth satellites generator. Astrophysics Source Code 
Library. https://rhodesmill.org/skyfield/
```

## ⚙️ Configuration

Edit these values in `2_add_jyotish_data.py`:

```python
INPUT_CSV = "earthquakes_1900_2025_min0.csv"
OUTPUT_CSV = "earthquakes_with_jyotish.csv"
```

## 🤝 Contributing

This is research code. Improvements welcome:
- Additional astrological calculations
- Performance optimizations
- Analysis scripts
- Visualization tools

## 📝 License

- USGS data: Public domain
- Jyotishganit: MIT License
- This processing code: Use freely for research

## 💡 Notes

- Processing is CPU-intensive but can run in background
- Output CSV is suitable for pandas, SQL databases, or analysis tools
- Consider compressing output file (gzip) to save space
- Full dataset provides statistical power for research

## 🔗 Related Files

- `CLOUD_PROCESSING_GUIDE.md` - Detailed guide for AWS/cloud processing
- `jyotishganit/` - Vedic astrology calculation library (if included locally)

---

**Questions or Issues?** Check logs in `processing.log` or review the code comments.

**Ready to start?** Run `python 2_add_jyotish_data.py` and let it process!
