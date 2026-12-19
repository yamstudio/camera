from decimal import Decimal

import piexif
import pytest

from src.cleopatra.exif import build_exif, to_dms, to_lens_specification, to_rational, write_exif
from tests.support import MAKE, MODEL, ROWS, make_jpeg, read_with_piexif


def test_to_rational():
  assert to_rational('1/125') == (1, 125)
  assert to_rational('2.8') == (14, 5)
  assert to_rational('8') == (8, 1)
  assert to_rational('1"') == (1, 1)
  assert to_rational('0.5') == (1, 2)


def test_to_dms():
  assert to_dms(Decimal('37.422')) == ((37, 1), (25, 1), (192000, 10000))
  assert to_dms(Decimal('-122.084')) == ((122, 1), (5, 1), (24000, 10000))  # sign lives in the Ref tag
  assert to_dms(Decimal('0')) == ((0, 1), (0, 1), (0, 10000))


def test_to_dms_never_yields_60_seconds():
  assert to_dms(Decimal('10.999999999999')) == ((11, 1), (0, 1), (0, 10000))
  assert to_dms(Decimal('10.99999')) == ((10, 1), (59, 1), (599640, 10000))


def test_lens_specification():
  assert to_lens_specification('24 70 2.8 2.8') == ((24, 1), (70, 1), (14, 5), (14, 5))
  assert to_lens_specification('50 50 ? ?') == ((50, 1), (50, 1), (0, 0), (0, 0))
  with pytest.raises(ValueError):
    to_lens_specification('50mm f/1.4')


def test_build_exif_typical_row():
  e = build_exif(ROWS['north_west'], make=MAKE, model=MODEL)
  assert e['0th'][piexif.ImageIFD.Make] == b'NIKON CORPORATION'
  assert e['0th'][piexif.ImageIFD.DateTime] == b'2024:05:01 12:30:00'  # no zone suffix
  assert e['Exif'][piexif.ExifIFD.OffsetTimeOriginal] == b'+08:00'
  assert e['Exif'][piexif.ExifIFD.ISOSpeedRatings] == 400
  assert e['GPS'][piexif.GPSIFD.GPSLatitudeRef] == b'N'
  assert e['GPS'][piexif.GPSIFD.GPSLongitudeRef] == b'W'
  assert e['GPS'][piexif.GPSIFD.GPSAltitudeRef] == 0


def test_negative_altitude_sets_below_sea_level_ref():
  e = build_exif({**ROWS['north_west'], 'GPS Altitude': -5}, make=MAKE, model=MODEL)
  assert e['GPS'][piexif.GPSIFD.GPSAltitudeRef] == 1
  assert e['GPS'][piexif.GPSIFD.GPSAltitude] == (5, 1)


def test_empty_cells_omit_tags():
  e = build_exif({'F Number': None, 'GPS Latitude': None, 'GPS Longitude': None, 'ISO': 200}, make=MAKE, model=MODEL)
  assert piexif.ExifIFD.FNumber not in e['Exif']
  assert e['GPS'] == {}
  assert e['Exif'][piexif.ExifIFD.ISOSpeedRatings] == 200


def test_bad_inputs_raise():
  with pytest.raises(ValueError):
    build_exif({'Time Zone': 'UTC+8'}, make=MAKE, model=MODEL)
  with pytest.raises(ValueError):
    build_exif({'GPS Latitude': '1.0', 'GPS Longitude': None}, make=MAKE, model=MODEL)


def test_write_exif_keeps_pixels_and_existing_tags(tmp_path):
  path = make_jpeg(tmp_path / 'a.JPG')
  existing = piexif.dump({'0th': {piexif.ImageIFD.Software: b'ScannerSoft 1.0'}})
  piexif.insert(existing, str(path))
  before = path.read_bytes()
  entropy_before = before[before.index(b'\xff\xda'):]  # start of scan data

  write_exif(path, build_exif(ROWS['north_west'], make=MAKE, model=MODEL))

  after = path.read_bytes()
  assert after[after.index(b'\xff\xda'):] == entropy_before  # image data untouched
  assert piexif.load(str(path))['0th'][piexif.ImageIFD.Software] == b'ScannerSoft 1.0'
  assert read_with_piexif(path)['Model'] == 'NIKON F2'
