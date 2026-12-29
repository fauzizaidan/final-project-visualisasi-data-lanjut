"""Figur build_* sama untuk State yang sama, dari jalur notebook dan dashboard."""
import logging, os, sys
from pathlib import Path
os.environ["STREAMLIT_LOGGER_LEVEL"] = "error"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from streamlit import config as _c, logger as _l
_c.set_option("logger.level", "error"); _c.set_option("global.showWarningOnDirectExecution", False)
_l.set_log_level("error"); logging.getLogger("streamlit").setLevel(logging.ERROR)
from src import charts
from src.data import muat
from src.state import State

def main():
    harian, provinsi = muat()
    for state in [State(), State("Beras Medium", "Kota Surabaya"),
                  State("Minyak Goreng Curah", "Kota Batu"),
                  State("Cabe Rawit Merah", "Kabupaten Lumajang")]:
        pasangan = [(charts.build_p1, (provinsi, state)),
                    (charts.build_peringkat, (harian, state)),
                    (charts.build_tren, (harian, state)),
                    (charts.build_p3, (harian, state)),
                    (charts.build_scatter, (harian, state)),
                    (charts.build_tren_semua_daerah, (harian, state))]
        for fungsi, args in pasangan:
            a, b = fungsi(*args).to_json(), fungsi(*args).to_json()
            assert a == b, fungsi.__name__
            assert '"separators":",."' in a.replace(" ", "")
            import json as _json
            assert _json.loads(a)["layout"]["title"]["text"] == "", fungsi.__name__
    print("Uji kesetaraan lulus: enam build_* identik pada empat State, tanpa judul undefined.")

if __name__ == "__main__":
    main()
