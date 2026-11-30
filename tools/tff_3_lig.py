"""Nesine 3. Lig içe aktarma (1, 2 ve 3. grup, kaynak TFF, bkz. tools/tff_fetch.py).
Seviye puanları editör (Claude) değerlendirmesi; listede olmayan 3, 19 yaş ve altı 2.5
(seviye ölçeği tüm liglerde ortak: 5 = ortalama Süper Lig oyuncusu).
Kullanım: her grup için python3 tools/tff_fetch.py fetch|espn tff-3-lig-<n>, sonra python3 tools/tff_3_lig.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from tff_1_lig import NAMES as NAMES_1, run  # noqa: E402

DEFAULT, YOUTH = 3.0, 2.5

GROUPS = {
    "tff-3-lig-1": {
        "4933": ("fatsa-belediyespor", "Fatsa Belediyespor", "Ordu"),
        "10580": ("karabuk-idmanyurdu", "Karabük İdmanyurdu", "Karabük"),
        "1092": ("kucukcekmece-sinopspor", "Küçükçekmece Sinopspor", "İstanbul"),
        "2780": ("amasyaspor", "Amasyaspor", "Amasya"),
        "3662": ("pazarspor", "Pazarspor", "Rize"),
        "98": ("duzcespor", "Düzcespor", "Düzce"),
        "4929": ("orduspor-1967", "Orduspor 1967", "Ordu"),
        "44": ("silivrispor", "Silivrispor", "İstanbul"),
        "1465": ("inkilap-fk", "İnkılap FK", "İstanbul"),
        "4491": ("kartal-bulvarspor", "Kartal Bulvarspor", "İstanbul"),
        "2744": ("beykoz-anadoluspor", "Beykoz Anadoluspor", "İstanbul"),
        "42": ("galataspor", "Galataspor", "İstanbul"),
        "3087": ("yalova-fk-77", "Yalova FK 77", "Yalova"),
        "11881": ("tokat-belediyespor", "Tokat Belediyespor", "Tokat"),
        "2434": ("zonguldakspor", "Zonguldakspor", "Zonguldak"),
        "3640": ("golcukspor", "Gölcükspor", "Kocaeli"),
        "3690": ("kdz-eregli-1980", "Kdz. Ereğli 1980 Spor", "Zonguldak"),
        "4485": ("buyukcekmece-gucu", "Büyükçekmece Gücü FK", "İstanbul"),
    },
    "tff-3-lig-2": {
        "4212": ("etimesgutspor", "Etimesgutspor", "Ankara"),
        "3": ("eskisehirspor", "Eskişehirspor", "Eskişehir"),
        "8486": ("gemlik-sumerbey", "Gemlik Sümerbey", "Bursa"),
        "135": ("balikesirspor", "Balıkesirspor", "Balıkesir"),
        "3598": ("karsiyaka", "Karşıyaka", "İzmir"),
        "8550": ("bursa-yildirimspor", "Bursa Yıldırımspor", "Bursa"),
        "136": ("bigaspor", "Bigaspor", "Çanakkale"),
        "4152": ("eskisehir-anadoluspor", "Eskişehir Anadoluspor", "Eskişehir"),
        "105": ("ayvalikgucu-belediyespor", "Ayvalıkgücü Belediyespor", "Balıkesir"),
        "3095": ("gaziemir-gog", "Gaziemir GOG", "İzmir"),
        "3808": ("alanya-1221", "Alanya 1221 FSK", "Antalya"),
        "5155": ("usakspor", "Uşakspor", "Uşak"),
        "1841": ("kepezspor", "Kepezspor", "Antalya"),
        "3591": ("altay", "Altay", "İzmir"),
        "6176": ("soke-1970", "Söke 1970 Spor", "Aydın"),
        "4274": ("bucaspor-1928", "Bucaspor 1928", "İzmir"),
        "384": ("denizli-idmanyurdu", "Denizli İdmanyurdu", "Denizli"),
        "6835": ("1922-aksehirspor", "1922 Akşehirspor", "Konya"),
    },
    "tff-3-lig-3": {
        "4844": ("malatya-yesilyurtspor", "Malatya Yeşilyurtspor", "Malatya"),
        "3840": ("bitlis-1916", "Bitlis 1916 FSK", "Bitlis"),
        "4398": ("erciyes-38", "Erciyes 38 FSK", "Kayseri"),
        "10337": ("mazidagi-fosfatspor", "Mazıdağı Fosfatspor", "Mardin"),
        "9399": ("nigde-belediyespor", "Niğde Belediyespor", "Niğde"),
        "186": ("kirikkale-fk", "Kırıkkale FK", "Kırıkkale"),
        "4517": ("karakopru-belediyespor", "Karaköprü Belediyespor", "Şanlıurfa"),
        "4499": ("kirsehir-fsk", "Kırşehir FSK", "Kırşehir"),
        "4228": ("yeni-mersin-idmanyurdu", "Yeni Mersin İdmanyurdu", "Mersin"),
        "3051": ("osmaniyespor", "Osmaniyespor FK", "Osmaniye"),
        "3196": ("diyarbekirspor", "Diyarbekirspor", "Diyarbakır"),
        "8742": ("adana-adaletgucu", "Adana Adaletgücü", "Adana"),
        "7787": ("yozgat-bozokspor", "Yozgat Bozokspor", "Yozgat"),
        "7890": ("agri-1970", "Ağrı 1970 Spor", "Ağrı"),
        "3666": ("1964-silifkespor", "1964 Silifkespor", "Mersin"),
        "3605": ("adanaspor", "Adanaspor", "Adana"),
        "165": ("karaman-fk", "Karaman FK", "Karaman"),
        "4879": ("yeni-malatyaspor", "Yeni Malatyaspor", "Malatya"),
    },
}
LABEL = {g: f"Nesine 3. Lig {g[-1]}. Grup" for g in GROUPS}

NAMES = dict(NAMES_1)

# Editör seviyeleri: kulüp slug -> {oyuncu adı: seviye}
CLASSES = {}

if __name__ == "__main__":
    for lg in sys.argv[1:] or GROUPS:
        run(lg, GROUPS[lg], CLASSES, NAMES, LABEL[lg], DEFAULT, YOUTH)
