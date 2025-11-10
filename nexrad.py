"""
NEXRAD Data Download Module

This module provides functionality to download NEXRAD Level II radar data
from AWS S3 given a date and radar site identifier.
"""

import nexradaws
import pyart
import matplotlib.pyplot as plt
from datetime import datetime, date
from pathlib import Path
from typing import Optional, List, Union


def download_nexrad_data(
    date_str: str,
    radar_site: str,
    output_dir: str = "./downloads",
    time_range: Optional[tuple] = None
) -> List[str]:
    """
    Download NEXRAD Level II data for a given date and radar site.
    
    Args:
        date_str: Date in format 'YYYY-MM-DD' (e.g., '2024-01-15')
        radar_site: 4-letter radar site identifier (e.g., 'KTLX', 'KFWS')
        output_dir: Directory to save downloaded files (default: './downloads')
        time_range: Optional tuple of (start_time, end_time) as datetime objects
                   to filter scans within a specific time range
    
    Returns:
        List of paths to downloaded files
    
    Example:
        >>> files = download_nexrad_data('2024-01-15', 'KTLX')
        >>> print(f"Downloaded {len(files)} files")
    """
    # Create output directory if it doesn't exist
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Initialize NEXRAD AWS interface
    conn = nexradaws.NexradAwsInterface()
    
    # Parse date string into year, month, day
    date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
    year = str(date_obj.year)
    month = str(date_obj.month).zfill(2)
    day = str(date_obj.day).zfill(2)
    
    # Get available scans for the date and site
    if time_range:
        start_time, end_time = time_range
        scans = conn.get_avail_scans_in_range(start_time, end_time, radar_site)
    else:
        scans = conn.get_avail_scans(year, month, day, radar_site)
    
    if not scans:
        print(f"No scans found for {radar_site} on {date_str}")
        return []
    
    print(f"Found {len(scans)} scans for {radar_site} on {date_str}")
    
    # Download the scans
    download_results = conn.download(scans, output_dir)
    
    # Extract file paths from successful downloads
    downloaded_files = [result.filepath for result in download_results.success]
    
    if download_results.failed_count > 0:
        print(f"Warning: {download_results.failed_count} files failed to download")
    
    print(f"Downloaded {len(downloaded_files)} files to {output_dir}")
    
    return downloaded_files


def download_nexrad_data_by_time_range(
    date_str: str,
    radar_site: str,
    start_hour: int,
    end_hour: int,
    output_dir: str = "./downloads"
) -> List[str]:
    """
    Download NEXRAD data for a specific date and time range.
    
    Args:
        date_str: Date in format 'YYYY-MM-DD' (e.g., '2024-01-15')
        radar_site: 4-letter radar site identifier (e.g., 'KTLX')
        start_hour: Start hour (0-23) in UTC
        end_hour: End hour (0-23) in UTC
        output_dir: Directory to save downloaded files (default: './downloads')
    
    Returns:
        List of paths to downloaded files
    """
    # Parse date
    date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
    
    # Create datetime objects for time range
    start_time = datetime.combine(date_obj, datetime.min.time().replace(hour=start_hour))
    end_time = datetime.combine(date_obj, datetime.min.time().replace(hour=end_hour))
    
    return download_nexrad_data(date_str, radar_site, output_dir, (start_time, end_time))


def plot_nexrad_data(
    file_path: Union[str, Path],
    output_path: Optional[Union[str, Path]] = None,
    field: str = 'reflectivity',
    sweep: int = 0,
    figsize: tuple = (10, 10)
) -> str:
    """
    Plot NEXRAD Level II data using pyart.
    
    Args:
        file_path: Path to the NEXRAD Level II file (.gz or uncompressed)
        output_path: Optional path to save the plot. If None, saves to plots folder with naming: radar_date_time_variable.png
        field: Radar field to plot (default: 'reflectivity')
                Common fields: 'reflectivity', 'velocity', 'spectrum_width'
        sweep: Sweep/elevation angle index to plot (default: 0, lowest elevation)
        figsize: Figure size tuple (width, height) in inches
    
    Returns:
        Path to the saved plot file
    
    Example:
        >>> plot_path = plot_nexrad_data('./downloads/KTLX20240115_120000_V06')
        >>> print(f"Plot saved to: {plot_path}")
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        raise FileNotFoundError(f"NEXRAD file not found: {file_path}")
    
    print(f"Reading NEXRAD file: {file_path.name}")
    
    # Read the radar file using pyart
    radar = pyart.io.read_nexrad_archive(str(file_path))
    
    # Get available fields
    available_fields = list(radar.fields.keys())
    print(f"Available fields: {', '.join(available_fields)}")
    
    # Use reflectivity if the requested field is not available
    if field not in available_fields:
        # Try common variations
        if 'reflectivity' in field.lower():
            for alt_field in ['reflectivity_horizontal', 'DBZ', 'reflectivity']:
                if alt_field in available_fields:
                    field = alt_field
                    print(f"Using field: {field}")
                    break
        else:
            # Use the first available field
            field = available_fields[0]
            print(f"Field '{field}' not found, using: {field}")
    
    # Create the display
    display = pyart.graph.RadarDisplay(radar)
    
    # Create figure
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(111)
    
    # Plot the radar data
    display.plot_ppi(
        field,
        sweep=sweep,
        ax=ax,
        title_flag=False,
        colorbar_flag=True,
        colorbar_label=field.replace('_', ' ').title()
    )
    
    # Add title with file information
    radar_time = pyart.util.datetime_from_radar(radar)
    title = f"{radar.metadata['instrument_name']} - {radar_time.strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ax.set_title(title, fontsize=12, fontweight='bold')
    
    # Extract radar site, date, and time from filename or metadata
    filename = file_path.stem  # Remove extension
    radar_site = radar.metadata.get('instrument_name', 'UNKNOWN')
    
    # Try to parse from filename (format: RADAR_SITE_YYYYMMDD_HHMMSS_V##)
    # Or use metadata
    if radar_time:
        date_str = radar_time.strftime('%Y%m%d')
        time_str = radar_time.strftime('%H%M%S')
    else:
        # Fallback: try to parse from filename
        import re
        match = re.match(r'([A-Z]{4})(\d{8})_(\d{6})', filename)
        if match:
            radar_site = match.group(1)
            date_str = match.group(2)
            time_str = match.group(3)
        else:
            # Last resort: use current date/time
            date_str = datetime.now().strftime('%Y%m%d')
            time_str = datetime.now().strftime('%H%M%S')
    
    # Sanitize field name for filename (replace underscores with hyphens if needed, or keep as is)
    field_name = field.replace('_', '_')  # Keep underscores
    
    # Set output path
    if output_path is None:
        # Create plots folder in the same directory as the input file
        plots_dir = file_path.parent / "plots"
        plots_dir.mkdir(exist_ok=True)
        
        # Format: radar_date_time_variable.png
        output_filename = f"{radar_site}_{date_str}_{time_str}_{field_name}.png"
        output_path = plots_dir / output_filename
    else:
        output_path = Path(output_path)
        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Save the plot
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"Plot saved to: {output_path}")
    
    return str(output_path)


def plot_multiple_nexrad_files(
    file_paths: List[Union[str, Path]],
    output_dir: Optional[Union[str, Path]] = None,
    field: str = 'reflectivity',
    sweep: int = 0
) -> List[str]:
    """
    Plot multiple NEXRAD files and save plots.
    
    Args:
        file_paths: List of paths to NEXRAD Level II files
        output_dir: Optional directory to save plots. If None, saves to plots folder next to each file
        field: Radar field to plot (default: 'reflectivity')
        sweep: Sweep/elevation angle index to plot (default: 0)
    
    Returns:
        List of paths to saved plot files
    """
    plot_paths = []
    for file_path in file_paths:
        try:
            # If output_dir is specified, use it; otherwise let plot_nexrad_data create plots folder
            if output_dir:
                # Still use the automatic naming, but in the specified directory
                file_path_obj = Path(file_path)
                plots_dir = Path(output_dir) / "plots"
                plots_dir.mkdir(parents=True, exist_ok=True)
                # We'll let plot_nexrad_data handle the naming, but we need to pass None
                # and modify the logic, or we can construct the path here
                # For now, pass None to use automatic naming in plots folder
                plot_path = plot_nexrad_data(file_path, None, field, sweep)
                # Move to output_dir if specified
                if output_dir and Path(plot_path).parent != plots_dir:
                    import shutil
                    new_path = plots_dir / Path(plot_path).name
                    shutil.move(plot_path, new_path)
                    plot_path = str(new_path)
            else:
                plot_path = plot_nexrad_data(file_path, None, field, sweep)
            plot_paths.append(plot_path)
        except Exception as e:
            print(f"Error plotting {file_path}: {e}")
            continue
    
    return plot_paths


def download_and_plot_sequential_scans(
    start_datetime: datetime,
    radar_site: str,
    n_additional: int,
    output_dir: str = "./downloads",
    plots_dir: Optional[Union[str, Path]] = None,
    field: str = 'reflectivity',
    sweep: int = 0
) -> List[str]:
    """
    Download and plot a scan at a given datetime plus n additional sequential scans.
    
    Args:
        start_datetime: Starting datetime for the first scan
        radar_site: 4-letter radar site identifier (e.g., 'KTLX')
        n_additional: Number of additional scans to download and plot after the start datetime
        output_dir: Directory to save downloaded files (default: './downloads')
        plots_dir: Directory to save plots. If None, uses 'plots' folder at root
        field: Radar field to plot (default: 'reflectivity')
        sweep: Sweep/elevation angle index to plot (default: 0)
    
    Returns:
        List of paths to saved plot files
    
    Example:
        >>> from datetime import datetime
        >>> start = datetime(2024, 1, 15, 12, 0, 0)
        >>> plots = download_and_plot_sequential_scans(start, 'KTLX', 3)
        >>> print(f"Created {len(plots)} plots")
    """
    # Initialize NEXRAD AWS interface
    conn = nexradaws.NexradAwsInterface()
    
    # Get date string for the start datetime
    date_str = start_datetime.strftime('%Y-%m-%d')
    year = str(start_datetime.year)
    month = str(start_datetime.month).zfill(2)
    day = str(start_datetime.day).zfill(2)
    
    # Get all available scans for the day
    all_scans = conn.get_avail_scans(year, month, day, radar_site)
    
    if not all_scans:
        print(f"No scans found for {radar_site} on {date_str}")
        return []
    
    # Filter scans to find those at or after the start datetime
    # Scans are typically sorted by time, so we can find the first one >= start_datetime
    selected_scans = []
    for scan in all_scans:
        # Parse the scan time from the scan key
        # Format: YYYY/MM/DD/RADAR_SITE/RADAR_SITE_YYYYMMDD_HHMMSS_V##.gz
        try:
            scan_key = scan.key
            # Extract the filename part
            filename = scan_key.split('/')[-1]
            # Parse datetime from filename: RADAR_SITE_YYYYMMDD_HHMMSS_V##
            import re
            match = re.search(r'(\d{8})_(\d{6})', filename)
            if match:
                date_part = match.group(1)
                time_part = match.group(2)
                scan_datetime = datetime.strptime(f"{date_part}_{time_part}", "%Y%m%d_%H%M%S")
                
                if scan_datetime >= start_datetime:
                    selected_scans.append(scan)
                    if len(selected_scans) > n_additional:
                        break
        except Exception as e:
            print(f"Error parsing scan time: {e}")
            continue
    
    if not selected_scans:
        print(f"No scans found at or after {start_datetime} for {radar_site}")
        return []
    
    # Limit to the requested number (1 initial + n_additional)
    selected_scans = selected_scans[:n_additional + 1]
    
    print(f"Found {len(selected_scans)} scans starting from {start_datetime}")
    print(f"  First scan: {selected_scans[0].key}")
    if len(selected_scans) > 1:
        print(f"  Last scan: {selected_scans[-1].key}")
    
    # Create output directory if it doesn't exist
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Download the scans
    download_results = conn.download(selected_scans, output_dir)
    downloaded_files = [result.filepath for result in download_results.success]
    
    if download_results.failed_count > 0:
        print(f"Warning: {download_results.failed_count} files failed to download")
    
    print(f"Downloaded {len(downloaded_files)} files to {output_dir}")
    
    # Set up plots directory
    if plots_dir is None:
        plots_dir = Path("plots")
    else:
        plots_dir = Path(plots_dir)
    plots_dir.mkdir(parents=True, exist_ok=True)
    
    # Plot all downloaded files
    plot_paths = []
    for file_path in downloaded_files:
        try:
            # Read file to get metadata for naming
            radar = pyart.io.read_nexrad_archive(str(file_path))
            radar_time = pyart.util.datetime_from_radar(radar)
            radar_site_meta = radar.metadata.get('instrument_name', radar_site)
            date_str_plot = radar_time.strftime('%Y%m%d')
            time_str_plot = radar_time.strftime('%H%M%S')
            
            # Construct output path in plots folder
            output_filename = f"{radar_site_meta}_{date_str_plot}_{time_str_plot}_{field}.png"
            output_path_plot = plots_dir / output_filename
            
            plot_path = plot_nexrad_data(
                file_path,
                output_path=output_path_plot,
                field=field,
                sweep=sweep
            )
            plot_paths.append(plot_path)
        except Exception as e:
            print(f"Error plotting {file_path}: {e}")
            continue
    
    print(f"Created {len(plot_paths)} plots in {plots_dir}")
    
    return plot_paths


if __name__ == "__main__":
    # Example usage
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python nexrad.py <date> <radar_site> [output_dir]")
        print("Example: python nexrad.py 2024-01-15 KTLX")
        sys.exit(1)
    
    date_arg = sys.argv[1]
    site_arg = sys.argv[2]
    output_arg = sys.argv[3] if len(sys.argv) > 3 else "./downloads"
    
    files = download_nexrad_data(date_arg, site_arg, output_arg)
    print(f"\nDownload complete. Files saved to: {output_arg}")
    
    # Plot the first file if any were downloaded
    if files:
        print(f"\nPlotting first file: {files[0]}")
        plot_path = plot_nexrad_data(files[0])
        print(f"Plot saved to: {plot_path}")

