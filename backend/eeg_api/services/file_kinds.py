import lzma
import zipfile
import zlib

RECORDING_SUFFIXES = ('.xdf', '.csv', '.bdf', '.edf')
ZIP_PROBLEMS = (zipfile.BadZipFile, zlib.error, lzma.LZMAError, EOFError, RuntimeError, ValueError)
