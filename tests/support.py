"""Shared helpers: synthetic JPEGs, fixture rows, and tag read-back."""

from pathlib import Path

import piexif
from PIL import Image

# Invented data only. Never put real locations or photo logs here.
ROWS = {
  'north_west': {
    'Date Time': '2024:05:01 12:30:00', 'Time Zone': '+08:00', 'F Number': '2.8',
    'Exposure Time': '1/125', 'Focal Length': 50, 'ISO': 400,
    'Lens Make': 'Nikon', 'Lens Model': 'Nikkor 50mm f/1.4', 'Lens Info': '50 50 1.4 1.4',
    'GPS Latitude': '37.422', 'GPS Longitude': '-122.084', 'GPS Altitude': 10,
  },
  'south_east_half_hour_zone': {
    'Date Time': '2023:11:30 06:05:09', 'Time Zone': '+05:30', 'F Number': '1.4',
    'Exposure Time': '1/1000', 'Focal Length': 35, 'ISO': 100,
    'Lens Make': 'Nikon', 'Lens Model': 'Nikkor 35mm f/2', 'Lens Info': '35 35 2 2',
    'GPS Latitude': '-33.8567', 'GPS Longitude': '151.2153', 'GPS Altitude': 0,
  },
  'apostrophe_in_lens_name': {
    'Date Time': '2022:01:02 23:59:59', 'Time Zone': '-07:00', 'F Number': '8',
    'Exposure Time': '1/4', 'Focal Length': 105, 'ISO': 50,
    'Lens Make': "O'Brien", 'Lens Model': "Micro-Nikkor 105mm f/2.5 'Ai'", 'Lens Info': '105 105 2.5 2.5',
    'GPS Latitude': '0.5', 'GPS Longitude': '-0.25', 'GPS Altitude': 1234,
  },
}
MAKE, MODEL = 'NIKON CORPORATION', 'NIKON F2'

def make_jpeg(path: Path) -> Path:
  Image.new('L', (8, 8), 128).save(path, 'JPEG')
  return path


def _ratio(r) -> float:
  return r[0] / r[1]


def _dms(parts) -> float:
  return _ratio(parts[0]) + _ratio(parts[1]) / 60 + _ratio(parts[2]) / 3600


def read_with_piexif(path: Path) -> dict:
  """Read the tags we write back from a JPEG as plain Python values."""
  e = piexif.load(str(path))
  z, x, g = e['0th'], e['Exif'], e['GPS']
  text = lambda b: b.decode('utf-8')
  lens = ' '.join(f'{_ratio(r):g}' for r in x[piexif.ExifIFD.LensSpecification])
  return {
    'Make': text(z[piexif.ImageIFD.Make]), 'Model': text(z[piexif.ImageIFD.Model]),
    'ModifyDate': text(z[piexif.ImageIFD.DateTime]),
    'DateTimeOriginal': text(x[piexif.ExifIFD.DateTimeOriginal]),
    'CreateDate': text(x[piexif.ExifIFD.DateTimeDigitized]),
    'OffsetTime': text(x[piexif.ExifIFD.OffsetTime]),
    'OffsetTimeOriginal': text(x[piexif.ExifIFD.OffsetTimeOriginal]),
    'OffsetTimeDigitized': text(x[piexif.ExifIFD.OffsetTimeDigitized]),
    'ExposureTime': _ratio(x[piexif.ExifIFD.ExposureTime]),
    'FNumber': _ratio(x[piexif.ExifIFD.FNumber]),
    'ISO': x[piexif.ExifIFD.ISOSpeedRatings],
    'FocalLength': _ratio(x[piexif.ExifIFD.FocalLength]),
    'LensMake': text(x[piexif.ExifIFD.LensMake]), 'LensModel': text(x[piexif.ExifIFD.LensModel]),
    'LensInfo': lens,
    'GPSLatitudeRef': text(g[piexif.GPSIFD.GPSLatitudeRef]), 'GPSLatitude': _dms(g[piexif.GPSIFD.GPSLatitude]),
    'GPSLongitudeRef': text(g[piexif.GPSIFD.GPSLongitudeRef]), 'GPSLongitude': _dms(g[piexif.GPSIFD.GPSLongitude]),
    'GPSAltitudeRef': g[piexif.GPSIFD.GPSAltitudeRef], 'GPSAltitude': _ratio(g[piexif.GPSIFD.GPSAltitude]),
  }
