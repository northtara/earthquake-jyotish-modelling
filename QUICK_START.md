# Earthquake Modeling - Quick Reference

## Files in this folder:

1. **1_fetch_earthquake_data.py** - Downloads data from USGS (already completed)
2. **2_add_jyotish_data.py** - Adds Jyotish calculations (main processing script)
3. **earthquakes_1900_2025_min0.csv** - Input data (763MB, 4.5M rows)
4. **earthquakes_with_jyotish.csv** - Output data (will be created, ~2-3GB)
5. **README.md** - Complete documentation

## Quick Start Commands:

```bash
# Navigate to folder
cd /Users/sid/NorthTaraResearch/earthquake_modeling

# Run processing
python 2_add_jyotish_data.py

# OR run in background
nohup python 2_add_jyotish_data.py > processing.log 2>&1 &

# Monitor progress
tail -f processing.log
```

## What gets added to each earthquake:

✅ Panchanga: Tithi, Nakshatra, Yoga, Karana, Vaara
✅ Lagna: Sign, degrees, nakshatra, pada  
✅ 9 Planets: Each with sign, degrees, nakshatra, pada, house, motion
✅ Timezone metadata

Total: ~65 new columns per earthquake

## Performance:

- Speed: ~8-10 rows/second on your machine
- Time: ~6 days for full dataset
- Can be interrupted and resumed anytime

## Next Steps:

1. Review README.md for complete documentation
2. Run the processing script
3. Use output CSV for analysis/modeling

That's it! The folder is clean and ready to use. 🚀
