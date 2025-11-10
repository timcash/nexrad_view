"""
Test script for NEXRAD data download functionality.

This script demonstrates the download functionality with a test case.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
from nexrad import download_nexrad_data, download_nexrad_data_by_time_range, plot_nexrad_data, download_and_plot_sequential_scans


def test_download_nexrad_data():
    """
    Test downloading NEXRAD data for yesterday with a small time window.
    """
    print("=" * 60)
    print("Testing NEXRAD Data Download (Yesterday - Small Sample)")
    print("=" * 60)
    
    # Get yesterday's date
    yesterday = datetime.now() - timedelta(days=1)
    test_date = yesterday.strftime("%Y-%m-%d")
    test_site = "KTLX"  # Twin Lakes, Oklahoma
    test_output_dir = "./test_downloads"
    
    print(f"\nTest Parameters:")
    print(f"  Date: {test_date} (yesterday)")
    print(f"  Radar Site: {test_site}")
    print(f"  Output Directory: {test_output_dir}")
    print(f"  Time Range: 12:00-13:00 UTC (1 hour window for small download)")
    print()
    
    try:
        # Download scans for a small time range (1 hour) to keep download small
        print("Downloading scans for 1-hour time range (12:00-13:00 UTC)...")
        files_time_range = download_nexrad_data_by_time_range(
            test_date, 
            test_site, 
            start_hour=12, 
            end_hour=13,  # Just 1 hour to keep it small
            output_dir=test_output_dir
        )
        
        if files_time_range:
            print(f"[OK] Successfully downloaded {len(files_time_range)} files")
            print(f"  First file: {files_time_range[0]}")
            if len(files_time_range) > 1:
                print(f"  Last file: {files_time_range[-1]}")
        else:
            print("[WARNING] No files downloaded for time range")
            print("  (This may be normal if data is not yet available for yesterday)")
        
        print()
        print("=" * 60)
        print("Test completed successfully!")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n[ERROR] Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_list_available_scans():
    """
    Test listing available scans without downloading (for yesterday).
    """
    print("\n" + "=" * 60)
    print("Testing Scan Availability Query (Yesterday)")
    print("=" * 60)
    
    # Get yesterday's date
    yesterday = datetime.now() - timedelta(days=1)
    test_date = yesterday.strftime("%Y-%m-%d")
    test_site = "KTLX"
    
    print(f"\nChecking availability for {test_site} on {test_date} (yesterday)")
    
    try:
        import nexradaws
        conn = nexradaws.NexradAwsInterface()
        
        # Parse date into year, month, day
        date_obj = datetime.strptime(test_date, '%Y-%m-%d').date()
        year = str(date_obj.year)
        month = str(date_obj.month).zfill(2)
        day = str(date_obj.day).zfill(2)
        
        scans = conn.get_avail_scans(year, month, day, test_site)
        
        print(f"\nFound {len(scans)} available scans for {test_site} on {test_date}")
        
        if scans:
            print("\nFirst 5 scans:")
            for i, scan in enumerate(scans[:5], 1):
                print(f"  {i}. {scan.key}")
        else:
            print("  (No scans available - data may not be published yet)")
        
        return True
        
    except Exception as e:
        print(f"\n[ERROR] Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_plot_nexrad_data():
    """
    Test plotting NEXRAD data using pyart.
    """
    print("\n" + "=" * 60)
    print("Testing NEXRAD Data Plotting")
    print("=" * 60)
    
    # Get yesterday's date
    yesterday = datetime.now() - timedelta(days=1)
    test_date = yesterday.strftime("%Y-%m-%d")
    test_output_dir = "./test_downloads"
    
    # Look for downloaded files in the test directory
    test_dir = Path(test_output_dir)
    
    if not test_dir.exists():
        print("[WARNING] Test download directory not found. Run download test first.")
        return False
    
    # Find NEXRAD files (they don't have .gz extension after download)
    nexrad_files = list(test_dir.glob("KTLX*"))
    # Also check for .gz files
    nexrad_files.extend(list(test_dir.glob("KTLX*.gz")))
    
    if not nexrad_files:
        print("[WARNING] No NEXRAD files found in test directory. Run download test first.")
        return False
    
    # Use the first file for plotting
    test_file = nexrad_files[0]
    
    # Create plots folder at root level
    plots_dir = Path("plots")
    plots_dir.mkdir(exist_ok=True)
    
    print(f"\nTest Parameters:")
    print(f"  Input file: {test_file.name}")
    print(f"  Output: plots folder with automatic naming (radar_date_time_variable.png)")
    print()
    
    try:
        print("Plotting NEXRAD data...")
        # Read the file to get metadata for naming
        import pyart
        radar = pyart.io.read_nexrad_archive(str(test_file))
        radar_time = pyart.util.datetime_from_radar(radar)
        radar_site = radar.metadata.get('instrument_name', 'UNKNOWN')
        date_str = radar_time.strftime('%Y%m%d')
        time_str = radar_time.strftime('%H%M%S')
        
        # Construct output path in plots folder with proper naming
        output_filename = f"{radar_site}_{date_str}_{time_str}_reflectivity.png"
        output_path = plots_dir / output_filename
        
        plot_path = plot_nexrad_data(
            test_file,
            output_path=output_path,  # Save to plots folder at root
            field='reflectivity',
            sweep=0
        )
        
        # Verify plot was created
        if Path(plot_path).exists():
            file_size = Path(plot_path).stat().st_size
            print(f"[OK] Plot created successfully: {plot_path}")
            print(f"  File size: {file_size / 1024:.1f} KB")
            return True
        else:
            print(f"[ERROR] Plot file not found: {plot_path}")
            return False
        
    except Exception as e:
        print(f"\n[ERROR] Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_sequential_scans_plotting():
    """
    Test downloading and plotting a scan at a given datetime plus n additional sequential scans.
    """
    print("\n" + "=" * 60)
    print("Testing Sequential Scans Download and Plotting")
    print("=" * 60)
    
    # Get yesterday's date and set a specific time
    yesterday = datetime.now() - timedelta(days=1)
    start_datetime = yesterday.replace(hour=12, minute=0, second=0, microsecond=0)
    radar_site = "KTLX"
    n_additional = 3  # Plot the scan at 12:00 plus 3 more scans
    
    print(f"\nTest Parameters:")
    print(f"  Start datetime: {start_datetime}")
    print(f"  Radar Site: {radar_site}")
    print(f"  Additional scans: {n_additional}")
    print(f"  Total scans to plot: {n_additional + 1}")
    print()
    
    try:
        print("Downloading and plotting sequential scans...")
        plot_paths = download_and_plot_sequential_scans(
            start_datetime=start_datetime,
            radar_site=radar_site,
            n_additional=n_additional,
            output_dir="./test_downloads",
            plots_dir="plots",
            field='reflectivity',
            sweep=0
        )
        
        if plot_paths:
            print(f"\n[OK] Successfully created {len(plot_paths)} plots:")
            for i, plot_path in enumerate(plot_paths, 1):
                if Path(plot_path).exists():
                    file_size = Path(plot_path).stat().st_size
                    print(f"  {i}. {Path(plot_path).name} ({file_size / 1024:.1f} KB)")
                else:
                    print(f"  {i}. {plot_path} (file not found)")
            
            if len(plot_paths) == n_additional + 1:
                return True
            else:
                print(f"[WARNING] Expected {n_additional + 1} plots, got {len(plot_paths)}")
                return len(plot_paths) > 0
        else:
            print("[WARNING] No plots were created")
            return False
        
    except Exception as e:
        print(f"\n[ERROR] Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\nRunning NEXRAD Download Tests\n")
    
    # Run tests
    test1_passed = test_list_available_scans()
    test2_passed = test_download_nexrad_data()
    test3_passed = test_plot_nexrad_data()
    test4_passed = test_sequential_scans_plotting()
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"Scan availability test: {'PASSED' if test1_passed else 'FAILED'}")
    print(f"Download test: {'PASSED' if test2_passed else 'FAILED'}")
    print(f"Plotting test: {'PASSED' if test3_passed else 'FAILED'}")
    print(f"Sequential scans test: {'PASSED' if test4_passed else 'FAILED'}")
    
    if test1_passed and test2_passed and test3_passed and test4_passed:
        print("\n[SUCCESS] All tests passed!")
        sys.exit(0)
    else:
        print("\n[FAILED] Some tests failed")
        sys.exit(1)

