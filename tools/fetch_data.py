"""Re-download the LibreOffice thesauri and rebuild data/thesaurus_*.json.gz.

Only needed if you want to refresh the bundled dictionaries:  python tools/fetch_data.py
"""
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
BASE = "https://raw.githubusercontent.com/LibreOffice/dictionaries/master/"
FILES = ["en/th_en_US_v2.dat", "uk_UA/th_uk_UA.dat", "ru_RU/th_ru_RU_M_aot_and_v2.dat"]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        dest = RAW / Path(f).name
        print("downloading", f)
        urllib.request.urlretrieve(BASE + f, dest)
    import build_thesauri

    build_thesauri.main()


if __name__ == "__main__":
    main()
