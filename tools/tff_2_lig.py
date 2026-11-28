"""Nesine 2. Lig içe aktarma (Beyaz ve Kırmızı grup, kaynak TFF, bkz. tools/tff_fetch.py).
Seviye puanları editör (Claude) değerlendirmesi; listede olmayan 3.5, 19 yaş ve altı 3
(seviye ölçeği tüm liglerde ortak: 5 = ortalama Süper Lig oyuncusu).
Kullanım: python3 tools/tff_fetch.py fetch tff-2-lig-beyaz && python3 tools/tff_fetch.py espn tff-2-lig-beyaz
          (aynısı tff-2-lig-kirmizi için) && python3 tools/tff_2_lig.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from tff_1_lig import NAMES as NAMES_1, run  # noqa: E402

DEFAULT, YOUTH = 3.5, 3.0

# grup -> TFF kulüp kimliği -> (slug, ad, şehir)
GROUPS = {
    "tff-2-lig-beyaz": {
        "8722": ("mus-spor", "Muşspor", "Muş"),
        "37": ("elazigspor", "Elazığspor", "Elazığ"),
        "2720": ("aliaga-fk", "Aliağa FK", "İzmir"),
        "31": ("sanliurfaspor", "Şanlıurfaspor", "Şanlıurfa"),
        "3276": ("inegol-kafkasspor", "İnegöl Kafkasspor", "Bursa"),
        "746": ("gebzespor", "Gebzespor", "Kocaeli"),
        "5044": ("corluspor-1947", "Çorluspor 1947", "Tekirdağ"),
        "3641": ("erbaaspor", "Erbaaspor", "Tokat"),
        "10300": ("sebat-spor", "Sebat Spor", "Trabzon"),
        "6496": ("68-aksaray-belediyespor", "68 Aksaray Belediyespor", "Aksaray"),
        "4355": ("ankaraspor", "Ankaraspor", "Ankara"),
        "1484": ("isparta-32-spor", "Isparta 32 Spor", "Isparta"),
        "1120": ("menemen-fk", "Menemen FK", "İzmir"),
        "497": ("somaspor", "Somaspor", "Manisa"),
        "4342": ("kastamonuspor", "Kastamonuspor", "Kastamonu"),
        "6039": ("arnavutkoy-belediyesi", "Arnavutköy Belediyesi", "İstanbul"),
        "121": ("hatayspor", "Hatayspor", "Hatay"),
        "3603": ("adana-demirspor", "Adana Demirspor", "Adana"),
    },
    "tff-2-lig-kirmizi": {
        "4910": ("52-orduspor", "52 Orduspor FK", "Ordu"),
        "2035": ("erzincanspor", "Erzincanspor", "Erzincan"),
        "3594": ("sakaryaspor", "Sakaryaspor", "Sakarya"),
        "9908": ("istiklalspor", "Kahramanmaraş İstiklalspor", "Kahramanmaraş"),
        "3096": ("beyoglu-yeni-carsi", "Beyoğlu Yeni Çarşı", "İstanbul"),
        "9498": ("adana-01-fk", "Adana 01 FK", "Adana"),
        "11": ("ankara-demirspor", "Ankara Demirspor", "Ankara"),
        "133": ("kutahyaspor", "Kütahyaspor", "Kütahya"),
        "3292": ("karacabey-belediyespor", "Karacabey Belediyespor", "Bursa"),
        "2375": ("1461-trabzon-fk", "1461 Trabzon FK", "Trabzon"),
        "7632": ("12-bingolspor", "12 Bingölspor", "Bingöl"),
        "50": ("kirklarelispor", "Kırklarelispor", "Kırklareli"),
        "3595": ("ankaragucu", "MKE Ankaragücü", "Ankara"),
        "58": ("fethiyespor", "Fethiyespor", "Muğla"),
        "4167": ("serikspor", "Serikspor", "Antalya"),
        "131": ("inegolspor", "İnegölspor", "Bursa"),
        "4258": ("iskenderunspor", "İskenderunspor", "Hatay"),
    },
}
LABEL = {"tff-2-lig-beyaz": "Nesine 2. Lig Beyaz Grup", "tff-2-lig-kirmizi": "Nesine 2. Lig Kırmızı Grup"}

NAMES = dict(NAMES_1)

# Editör seviyeleri: kulüp slug -> {oyuncu adı: seviye}
CLASSES = {
    "sakaryaspor": {"Kerim Frei": 4.5, "İlhan Depe": 4, "Berk İsmail Ünsal": 4, "Serkan Odabaşoğlu": 4, "Evren Korkmaz": 4},
    "ankaragucu": {"Mahmut Tekdemir": 4, "Halil İbrahim Pehlivan": 4, "Osman Çelik": 4, "Enes Tepecik": 4},
    "kutahyaspor": {"Halil İbrahim Sönmez": 4, "Serkan Köse": 4},
    "aliaga-fk": {"Okan Derici": 4, "Ahmet Metin Arslan": 4},
    "mus-spor": {"Erkam Reşmen": 4, "Seçim Can Koç": 4},
    "68-aksaray-belediyespor": {"Özkan Yıldırım": 4},
    "inegolspor": {"Harun Tekin": 4},
}

if __name__ == "__main__":
    for lg in sys.argv[1:] or GROUPS:
        run(lg, GROUPS[lg], CLASSES, NAMES, LABEL[lg], DEFAULT, YOUTH)
