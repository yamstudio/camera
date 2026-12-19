"""Pure derivation of EXIF values from a log row, and the in-place JPEG writer.

Nothing here touches polars or the spreadsheet, so it can be unit tested with
plain dicts. `build_exif` is the contract between the log schema and the photo.
"""

from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import re

import piexif

Rational = tuple[int, int]

_OFFSET = re.compile(r'^[+-]\d{2}:\d{2}$')
_ARCSEC_SCALE = 10_000  # seconds are stored as n/10000, as the old command did


def to_rational(text: str) -> Rational:
  """Parse '1/125', '2.8', '1"' or '0.5' into an exact (numerator, denominator)."""
  value = Fraction(text.strip().rstrip('"').strip())
  return (value.numerator, value.denominator)


def to_dms(decimal_degrees: Decimal | float | str) -> tuple[Rational, Rational, Rational]:
  """Absolute decimal degrees to ((d,1), (m,1), (s*10000,10000)).

  Works in integer units of 1/10000 arc second so seconds can never round up to 60.
  """
  total = round(abs(Decimal(str(decimal_degrees))) * 3600 * _ARCSEC_SCALE)
  degrees, rest = divmod(total, 3600 * _ARCSEC_SCALE)
  minutes, seconds = divmod(rest, 60 * _ARCSEC_SCALE)
  return ((degrees, 1), (minutes, 1), (seconds, _ARCSEC_SCALE))


def to_lens_specification(text: str) -> tuple[Rational, Rational, Rational, Rational]:
  """'50 50 1.4 1.4' (min/max focal length, min/max aperture); '?' means unknown."""
  parts = text.split()
  if len(parts) != 4:
    raise ValueError(f'Lens Info needs 4 values (min mm, max mm, min f, max f), got {text!r}')
  return tuple((0, 0) if p == '?' else to_rational(p) for p in parts)  # type: ignore[return-value]


def _text(value: str) -> bytes:
  return value.encode('utf-8')


def _present(row: dict, key: str) -> bool:
  return row.get(key) is not None and str(row[key]).strip() != ''


def build_exif(row: dict, make: str, model: str) -> dict:
  """Turn one derived log row into a piexif dict. Missing cells omit their tags.

  Expected keys: 'Date Time' ('YYYY:MM:DD HH:MM:SS', no zone), 'Time Zone' ('+08:00'),
  'F Number', 'Exposure Time', 'Focal Length', 'ISO', 'Lens Make', 'Lens Model',
  'Lens Info', 'GPS Latitude', 'GPS Longitude', 'GPS Altitude'.
  """
  zeroth: dict = {piexif.ImageIFD.Make: _text(make), piexif.ImageIFD.Model: _text(model)}
  exif: dict = {piexif.ExifIFD.ExifVersion: b'0232'}
  gps: dict = {}

  if _present(row, 'Date Time'):
    stamp = _text(row['Date Time'])
    zeroth[piexif.ImageIFD.DateTime] = stamp
    exif[piexif.ExifIFD.DateTimeOriginal] = stamp
    exif[piexif.ExifIFD.DateTimeDigitized] = stamp

  if _present(row, 'Time Zone'):
    offset = row['Time Zone'].strip()
    if not _OFFSET.match(offset):
      raise ValueError(f'Time Zone must look like +08:00, got {offset!r}')
    for tag in (piexif.ExifIFD.OffsetTime, piexif.ExifIFD.OffsetTimeOriginal, piexif.ExifIFD.OffsetTimeDigitized):
      exif[tag] = _text(offset)

  if _present(row, 'F Number'):
    exif[piexif.ExifIFD.FNumber] = to_rational(row['F Number'])
  if _present(row, 'Exposure Time'):
    exif[piexif.ExifIFD.ExposureTime] = to_rational(row['Exposure Time'])
  if _present(row, 'Focal Length'):
    exif[piexif.ExifIFD.FocalLength] = (int(row['Focal Length']), 1)
  if _present(row, 'ISO'):
    exif[piexif.ExifIFD.ISOSpeedRatings] = int(row['ISO'])
  if _present(row, 'Lens Make'):
    exif[piexif.ExifIFD.LensMake] = _text(row['Lens Make'])
  if _present(row, 'Lens Model'):
    exif[piexif.ExifIFD.LensModel] = _text(row['Lens Model'])
  if _present(row, 'Lens Info'):
    exif[piexif.ExifIFD.LensSpecification] = to_lens_specification(row['Lens Info'])

  has_lat, has_lon = _present(row, 'GPS Latitude'), _present(row, 'GPS Longitude')
  if has_lat != has_lon:
    raise ValueError('GPS Latitude and GPS Longitude must both be set or both be empty')
  if has_lat:
    lat, lon = Decimal(str(row['GPS Latitude'])), Decimal(str(row['GPS Longitude']))
    gps[piexif.GPSIFD.GPSLatitudeRef] = b'N' if lat >= 0 else b'S'
    gps[piexif.GPSIFD.GPSLatitude] = to_dms(lat)
    gps[piexif.GPSIFD.GPSLongitudeRef] = b'E' if lon >= 0 else b'W'
    gps[piexif.GPSIFD.GPSLongitude] = to_dms(lon)
  if _present(row, 'GPS Altitude'):
    altitude = int(row['GPS Altitude'])
    gps[piexif.GPSIFD.GPSAltitudeRef] = 0 if altitude >= 0 else 1
    gps[piexif.GPSIFD.GPSAltitude] = (abs(altitude), 1)

  if gps:
    gps[piexif.GPSIFD.GPSVersionID] = (2, 3, 0, 0)
  return {'0th': zeroth, 'Exif': exif, 'GPS': gps}


def write_exif(path: Path, new: dict) -> None:
  """Merge `new` over the file's existing EXIF and rewrite it in place.

  Pixel data is not re-encoded. Tags the file already has and we don't set are kept.
  """
  merged = piexif.load(str(path))
  for ifd, tags in new.items():
    merged[ifd].update(tags)
  piexif.insert(piexif.dump(merged), str(path))
