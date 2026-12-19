from pathlib import Path

from click import Path as ClickPath, echo, group, option
from polars import DataFrame, col, concat_str, lit, read_excel
from polars.datatypes import Date, Decimal, Time, String, Int32

from .exif import build_exif, write_exif

def _derive(df: DataFrame) -> DataFrame:
  """Add the columns the EXIF builder and the file lookup need. No I/O."""
  return df.with_columns(
    concat_str(
      [
        col("Date").dt.strftime("%Y:%m:%d "),
        col("Time").dt.strftime("%H:%M:%S")
      ]
    ).alias("Date Time"),
    concat_str(
      [
        col("Batch").cast(String).str.zfill(8),
        col("Seq").cast(String).str.zfill(4),
        lit(".JPG")
      ]
    ).alias("File Name")
  )

@group()
def main():
  pass

@main.command()
@option('--source', '-s', required=True, help='Source parameters file')
@option('--directory', '-d', default='.', type=ClickPath(file_okay=False, path_type=Path), show_default=True, help='Folder holding the JPEGs')
@option('--model', default="NIKON F2", show_default=True)
@option('--make', default="NIKON CORPORATION", show_default=True)
@option('--dry-run', is_flag=True, help='Report what would be written without touching any photo')
def sync(source: str, directory: Path, model: str, make: str, dry_run: bool):
    """
    Write EXIF from the source log into the matching JPEGs in the directory.
    """
    df = _derive(read_excel(
      source,
      schema_overrides={
        "Date": Date,
        "Time": Time,
        "F Number": String,
        "Exposure Time": String,
        "Focal Length": Int32,
        "GPS Latitude": Decimal(scale=12, precision=16),
        "GPS Longitude": Decimal(scale=12, precision=16),
        "GPS Altitude": Int32,
        "Lens Make": String,
        "Lens Model": String,
        "Lens Info": String,
        "ISO": Int32,
        "Time Zone": String,
        "Batch": Int32,
        "Seq": Int32,
        "Notes": String,
      }
    ))

    written = skipped = failed = 0
    for row in df.iter_rows(named=True):
      path = directory / row["File Name"]
      if not path.is_file():
        echo(f'skip {path}: no such file', err=True)
        skipped += 1
        continue
      try:
        exif = build_exif(row, make=make, model=model)
        if not dry_run:
          write_exif(path, exif)
      except Exception as error:
        echo(f'fail {path}: {error}', err=True)
        failed += 1
        continue
      echo(f'{"would write" if dry_run else "wrote"} {path}')
      written += 1
    echo(f'{written} written, {skipped} skipped, {failed} failed')
    if failed:
      raise SystemExit(1)
