#!/usr/bin/env python3
"""
OPTIMIZED VERSION with:
1. Multiprocessing (parallel workers)
2. Batch processing (reduce overhead)
3. Pre-loaded ephemeris in each worker
4. Minimal object creation
5. Fast timezone caching
6. No unnecessary calculations

Expected: 15-20+ rows/second = 2-3 days for 4.5M rows
"""

import csv
import os
import sys
from datetime import datetime
from dateutil import parser
from timezonefinder import TimezoneFinder
import pytz
from typing import Dict, Any, Optional, List
from functools import lru_cache
import multiprocessing as mp
from multiprocessing import Pool
import time

# Add path
jyotishganit_path = os.path.join(os.path.dirname(__file__), 'jyotishganit')
if jyotishganit_path not in sys.path:
    sys.path.insert(0, jyotishganit_path)

# Configuration
INPUT_CSV = "earthquakes_1900_2025_min0.csv"
OUTPUT_CSV = "earthquakes_with_jyotish.csv"
PLANET_NAMES = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

# Global timezone finder (shared across workers via fork)
_TF = TimezoneFinder()

# Pre-load ephemeris data in worker initializer
_WORKER_INITIALIZED = False

def init_worker():
    """Initialize worker process - pre-load astronomical data."""
    global _WORKER_INITIALIZED
    if not _WORKER_INITIALIZED:
        # Import here to ensure each worker loads it
        from jyotishganit.core.astronomical import get_ephemeris, get_timescale
        import jyotishganit.components.panchanga as panchanga
        
        # Force load ephemeris and Hipparcos data
        _ = get_ephemeris()
        _ = get_timescale()
        
        # Pre-load Spica star data (triggers hip_main.dat download)
        try:
            _ = panchanga.get_spica_star_object()
        except:
            pass  # Already downloaded
        
        _WORKER_INITIALIZED = True


@lru_cache(maxsize=4096)  # Larger cache
def get_timezone_cached(lon_rounded: float, lat_rounded: float) -> str:
    """Cached timezone lookup."""
    tzname = _TF.timezone_at(lng=lon_rounded, lat=lat_rounded)
    return tzname if tzname else 'UTC'


def process_row_ultra(row: Dict[str, str]) -> Optional[Dict[str, Any]]:
    """
    Ultra-fast row processing.
    Minimal overhead, direct calculation.
    """
    try:
        # Import inside to ensure worker has loaded modules
        from jyotishganit.core.astronomical import calculate_all_positions
        from jyotishganit.core.models import Person
        from jyotishganit.core.utils import longitude_to_zodiac, longitude_to_nakshatra
        import jyotishganit.components.panchanga as panchanga
        import jyotishganit.components.houses as houses
        
        # 1. Parse time (fast)
        dt_utc = parser.isoparse(row['time_iso'])
        if dt_utc.tzinfo is None:
            dt_utc = pytz.UTC.localize(dt_utc)
        
        # 2. Parse coords (fast)
        latitude = float(row['latitude'])
        longitude = float(row['longitude'])
        
        # 3. Timezone (cached)
        lat_r = round(latitude, 2)
        lon_r = round(longitude, 2)
        tzname = get_timezone_cached(lon_r, lat_r)
        
        # 4. Convert time (fast)
        if tzname == 'UTC':
            dt_local = dt_utc
            tz_offset = 0.0
        else:
            tz = pytz.timezone(tzname)
            dt_local = dt_utc.astimezone(tz)
            tz_offset = dt_local.utcoffset().total_seconds() / 3600
        
        dt_local_naive = dt_local.replace(tzinfo=None)
        
        # 5. Calculate chart (core computation)
        person = Person(
            birth_datetime=dt_local_naive,
            latitude=latitude,
            longitude=longitude,
            timezone_offset=tz_offset,
            name=None
        )
        
        ayanamsa, asc_lon, planets = calculate_all_positions(person)
        
        # 6. Houses (fast)
        house_objects = houses.calculate_houses(asc_lon)
        houses.update_house_occupants(house_objects, planets)
        
        # 7. Panchanga (medium)
        panch = panchanga.create_panchanga(dt_local_naive, tz_offset, ayanamsa.value)
        
        # 8. Extract data (fast) - direct assignment
        result = {
            # Original data
            'id': row['id'],
            'time_iso': row['time_iso'],
            'time_epoch_ms': row['time_epoch_ms'],
            'latitude': latitude,
            'longitude': longitude,
            'depth_km': row['depth_km'],
            'magnitude': row['magnitude'],
            'mag_type': row['mag_type'],
            'place': row['place'],
            'url': row['url'],
            
            # Panchanga
            'tithi': panch.tithi,
            'nakshatra': panch.nakshatra,
            'yoga': panch.yoga,
            'karana': panch.karana,
            'vaara': panch.vaara,
            
            # Lagna
            'lagna_sign': None,
            'lagna_degrees': None,
            'lagna_nakshatra': None,
            'lagna_pada': None,
            
            # Metadata
            'local_timezone': tzname,
            'timezone_offset_hours': round(tz_offset, 2),
        }
        
        # Lagna details
        asc_sign, asc_degrees = longitude_to_zodiac(asc_lon)
        asc_nak, asc_pada, _ = longitude_to_nakshatra(asc_lon)
        result['lagna_sign'] = asc_sign
        result['lagna_degrees'] = round(asc_degrees, 4)
        result['lagna_nakshatra'] = asc_nak
        result['lagna_pada'] = asc_pada
        
        # Planets - direct loop
        for idx, planet in enumerate(planets):
            prefix = PLANET_NAMES[idx].lower()
            result[f'{prefix}_sign'] = planet.sign
            result[f'{prefix}_degrees'] = round(planet.sign_degrees, 4)
            result[f'{prefix}_nakshatra'] = planet.nakshatra
            result[f'{prefix}_pada'] = planet.pada
            result[f'{prefix}_house'] = planet.house
            result[f'{prefix}_motion'] = planet.motion_type
        
        return result
        
    except Exception:
        return None


def process_batch(rows: List[Dict[str, str]]) -> List[Optional[Dict[str, Any]]]:
    """Process a batch of rows in one worker."""
    return [process_row_ultra(row) for row in rows]


def main():
    """Ultra-fast multiprocessing main loop."""
    cpu_count = mp.cpu_count()
    num_workers = cpu_count - 1 # Use ALL cores for maximum speed
    
    print(f"Earthquake Jyotishganit Processor [ULTRA MODE]")
    print(f"Input: {INPUT_CSV}")
    print(f"Output: {OUTPUT_CSV}")
    print(f"CPU cores: {cpu_count} (using {num_workers} workers)")
    print(f"Optimizations: batch processing, pre-loaded ephemeris, cached timezones")
    print("=" * 80)
    
    if not os.path.exists(INPUT_CSV):
        print(f"ERROR: Input file not found: {INPUT_CSV}")
        sys.exit(1)
    
    # Pre-download astronomical data ONCE in main process (before workers start)
    print("\nPre-loading astronomical data...")
    try:
        from jyotishganit.core.astronomical import get_ephemeris, get_timescale
        import jyotishganit.components.panchanga as panchanga
        
        _ = get_ephemeris()
        _ = get_timescale()
        _ = panchanga.get_spica_star_object()  # This downloads hip_main.dat
        print("  ✓ Ephemeris and Hipparcos data loaded")
    except Exception as e:
        print(f"  Note: {e}")
    
    # Load completed IDs
    completed_ids = set()
    if os.path.exists(OUTPUT_CSV):
        print(f"Loading completed IDs...")
        with open(OUTPUT_CSV, 'r', newline='', encoding='utf-8') as outfile:
            reader = csv.DictReader(outfile)
            for row in reader:
                if 'id' in row:
                    completed_ids.add(row['id'])
        print(f"  ✓ {len(completed_ids):,} already completed")
    
    print(f"Reading input file...")
    rows_to_process = []
    with open(INPUT_CSV, 'r', newline='', encoding='utf-8') as infile:
        reader = csv.DictReader(infile)
        for row in reader:
            if row.get('id') not in completed_ids:
                rows_to_process.append(row)
    

    # TEST MODE: Uncomment to process only first 100 rows
    if len(rows_to_process) > 100:
        print(f"  ⚠️  TEST MODE: Processing only first 100 rows (comment out to run full dataset)")
        rows_to_process = rows_to_process[:100]

    total = len(rows_to_process)
    print(f"  ✓ {total:,} rows to process")
    
    if total == 0:
        print("All done!")
        return
    
    # Batch size: larger batches = less overhead
    batch_size = 500  # Process 500 rows per worker task
    batches = [rows_to_process[i:i + batch_size] for i in range(0, total, batch_size)]
    print(f"  ✓ {len(batches)} batches of {batch_size} rows")
    
    print(f"\nStarting ULTRA processing with {num_workers} workers...")
    start_time = time.time()
    
    write_header = not os.path.exists(OUTPUT_CSV) or os.stat(OUTPUT_CSV).st_size == 0
    
    rows_processed = 0
    rows_succeeded = 0
    rows_failed = 0
    
    with open(OUTPUT_CSV, 'a', newline='', encoding='utf-8') as outfile:
        writer = None
        fieldnames = None
        
        # Pool with worker initializer
        with Pool(processes=num_workers, initializer=init_worker) as pool:
            # imap_unordered for best performance
            for batch_idx, batch_results in enumerate(pool.imap_unordered(process_batch, batches, chunksize=1), 1):
                
                for result in batch_results:
                    rows_processed += 1
                    
                    if result:
                        if writer is None:
                            fieldnames = list(result.keys())
                            writer = csv.DictWriter(outfile, fieldnames=fieldnames)
                            if write_header:
                                writer.writeheader()
                                write_header = False
                        
                        writer.writerow(result)
                        rows_succeeded += 1
                    else:
                        rows_failed += 1
                
                # Progress
                elapsed = time.time() - start_time
                rate = rows_processed / elapsed if elapsed > 0 else 0
                remaining = total - rows_processed
                eta = remaining / rate if rate > 0 else 0
                progress = (rows_processed / total) * 100
                
                if batch_idx % 10 == 0 or batch_idx == len(batches):
                    print(f"[{batch_idx}/{len(batches)}] "
                          f"{rows_processed:,}/{total:,} ({progress:.1f}%) | "
                          f"✓ {rows_succeeded:,} | ✗ {rows_failed:,} | "
                          f"{rate:.1f}/s | ETA: {eta/3600:.1f}h")
                
                # Flush every 20 batches
                if batch_idx % 20 == 0:
                    outfile.flush()
    
    elapsed = time.time() - start_time
    print("\n" + "=" * 80)
    print(f"ULTRA PROCESSING COMPLETE!")
    print(f"  Processed: {rows_processed:,}")
    print(f"  Succeeded: {rows_succeeded:,}")
    print(f"  Failed: {rows_failed:,}")
    print(f"  Time: {elapsed/3600:.2f}h ({elapsed/60:.1f}min)")
    print(f"  Rate: {rows_processed/elapsed:.2f} rows/second")
    print(f"Output: {OUTPUT_CSV}")
    print("=" * 80)


if __name__ == "__main__":
    mp.freeze_support()
    main()
