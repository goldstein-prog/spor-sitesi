"""Bütün liglerin puan durumunu günceller (ESPN, TFF ve resmî lig siteleri). Kadrolara dokunmaz.
Günlük otomatik görev (.github/workflows/gunluk-puan-durumu.yml) bunu çalıştırır, sonra site derlenir.
Kullanım: python3 tools/update_standings.py"""
import json, os, sys, traceback
sys.path.insert(0, os.path.dirname(__file__))
import espn_fetch, lp_fetch, resmi_ligler, tff_fetch  # noqa: E402
import tff_1_lig, tff_2_lig, tff_3_lig  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def tff_names(lg):
    meta = tff_1_lig.META if lg == "tff-1-lig" else {**tff_2_lig.GROUPS, **tff_3_lig.GROUPS}[lg]
    return {k: v[1] for k, v in meta.items()}


def main():
    leagues = [l["id"] for l in json.load(open(os.path.join(ROOT, "data", "leagues.json"), encoding="utf-8"))]
    failed = []
    for lg in leagues:
        try:
            if lg in espn_fetch.ESPN:
                espn_fetch.do_standings(lg)
            elif lg == lp_fetch.LEAGUE:
                lp_fetch.do_standings()
            elif lg in resmi_ligler.LEAGUES:
                resmi_ligler.do_standings(lg)
            elif lg in tff_fetch.LEAGUES:
                tff_fetch.do_standings(lg, tff_names(lg))
            else:
                print(f"{lg}: kaynak tanımlı değil, atlandı")
        except Exception:
            failed.append(lg)
            traceback.print_exc()
    if failed:
        print("BAŞARISIZ:", failed)
    # bir lig başarısız olsa bile diğerleri yayınlansın; hepsi başarısızsa hata ver
    sys.exit(1 if failed and len(failed) == len(leagues) else 0)


if __name__ == "__main__":
    main()
