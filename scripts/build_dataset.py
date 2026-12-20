import os
import requests
from icrawler.builtin import BingImageCrawler

# 30+ companies grouped by machine type & generation
# 8 queries x 5 images = ~40 images per generation (~360 total)
IMAGE_QUERIES = {
    "pillar_drill": {
        "gen1_belt_manual": [
            "Clarke floor standing belt drive pillar drill",
            "Siddhapura SEM Rajkot heavy duty pillar drill",
            "Pathak OR Esskay OR Prakash pillar drill machine India",
            "Sealey GDM160F floor standing pillar drill",
            "Axminster Workshop bench pillar drill",
            "Meddings OR Fobco vintage pillar drill press",
            "Holzmann OR Bernardo belt drive pillar drill",
            "ITCO OR Vikram pillar drilling machine India",
        ],
        "gen2_geared_head": [
            "Arboga geared head pillar drill machine",
            "Strands S68 geared head pillar drill",
            "Optimum Optidrill DH 28GS pillar drill",
            "Baileigh DP-1500G gear drive drill press",
            "HMT OR Batliboi radial pillar drilling machine",
            "Knuth KSB OR KBM geared head pillar drill",
            "Rajesh OR Yash all geared pillar drill India",
            "Meyer OR Warco geared head drilling machine",
        ],
        "gen3_digital_smart": [
            "Flott SB 18 Plus digital pillar drill",
            "Alzmetall Alztronic i16 digital pillar drill",
            "Flott TBZ digital drilling machine",
            "Alzmetall Alzstar iTRONIC pillar drill",
            "Sealey PDM10B digital display pillar drill",
            "Optimum Optidrill D23Pro OR DQ digital drill",
            "Knuth digital variable speed column drill",
            "Alzmetall AB 40 SV digital pillar drill",
        ],
    },
    "mill_drill": {
        "gen1_round_column": [
            "Rong Fu RF-31 round column mill drill",
            "JET JMD-18 mill drill machine",
            "Grizzly G1006 mill drill machine",
            "Baileigh MD-500G OR Enco RF-30 mill drill",
            "Batliboi universal milling machine India",
            "HMT FN2 OR M1TR vertical milling machine",
            "Prakash OR Pathak vertical milling machine India",
            "SIEG X2 mini milling drilling machine",
        ],
        "gen2_square_column_dro": [
            "Precision Matthews PM-30MV mill drill",
            "Grizzly G0704 mill drill DRO",
            "Warco WM 16 OR WM 18 mill drill DRO",
            "JET JMD-45VSPF square column mill drill",
            "Weiss WMD25LV OR Optimum OptiMill MH 25",
            "Baileigh VMD-828G geared mill drill",
            "Holzmann BF 20V OR Bernardo KF 25 mill drill",
            "SIEG SX2 OR SX3 super mini mill",
        ],
        "gen3_cnc": [
            "Tormach PCNC 440 benchtop CNC mill",
            "Tormach 770M CNC milling machine",
            "Haas Mini Mill CNC machine",
            "Syil X5 CNC milling machine",
            "Jyoti CNC OR BFW vertical machining center India",
            "Macpower CNC vertical milling machine India",
            "Sherline CNC benchtop milling machine",
            "Proxxon FF 500 CNC milling machine",
        ],
    },
    "drill_press": {
        "gen1_belt_manual": [
            "WEN 4208 8 inch 5 speed drill press",
            "Ryobi DP103L benchtop drill press",
            "Makita TB131 benchtop drill press",
            "Delta DP200 OR 17-900 drill press",
            "Rikon 30-100 benchtop drill press",
            "Scheppach DP16SL bench drill press",
            "Einhell TC-BD 350 OR TC-BD 630 drill press",
            "Craftsman OR Skil benchtop drill press",
        ],
        "gen2_variable_digital": [
            "Bosch PBD 40 digital bench drill press",
            "Scheppach DP60 digital drill press",
            "WEN 4214T variable speed drill press",
            "Powermatic PM2800B drill press",
            "JET JDP-17 OR JDP-15B drill press",
            "Shop Fox W1668 OR W1680 drill press",
            "Rikon 30-212VSR variable speed drill press",
            "Proxxon TBH OR TBM 220 bench drill",
        ],
        "gen3_smart_dvr": [
            "NOVA Voyager DVR drill press",
            "NOVA Viking 16 DVR drill press",
            "Powermatic PM2820EVS drill press",
            "NOVA Voyager DVR control panel screen",
            "Bosch PBD 40 digital LCD display close up",
            "Flott smart pillar drill OLED panel",
            "industrial drill press VFD inverter control box",
            "modern electronic variable speed drill press head",
        ],
    },
    "local_and_nameplates": {
        "reference_plates": [
            "electric motor nameplate metal spec plate",
            "industrial machine metal serial number plate",
            "old rusted drilling machine nameplate India",
            "Rajkot unbranded pillar drill workshop India",
        ]
    },
}

DIRECT_PDFS = [
    ("pillar_drill", "gen1", "clarke_cdp5eb.pdf", "https://www.farnell.com/datasheets/2608162.pdf"),
    ("pillar_drill", "gen3", "flott_sb18_plus.pdf", "https://static.brw.ch/pdf/583515_MANUAL_ENG.pdf"),
    ("mill_drill", "gen1", "rongfu_series.pdf", "https://rongfu.com/wp-content/uploads/2021/04/MILLINGDRILLING.pdf"),
    ("mill_drill", "gen2", "precision_matthews_pm30mv.pdf", "https://macclab.com/wp-content/uploads/2022/01/PM-30MV-v3-2020-10.pdf"),
    ("mill_drill", "gen3", "tormach_pcnc440.pdf", "https://tormach.com/media/asset/u/m/um10372_pcnc440_manual_1121a_web.pdf"),
    ("drill_press", "gen2", "powermatic_pm2800b.pdf", "https://www.purdue.edu/bidc/wp-content/uploads/2022/07/Drill-Press_manual-2.pdf"),
    ("drill_press", "gen3", "nova_voyager_dvr.pdf", "https://www.teknatool.com/wp-content/uploads/2019/07/833-Voyager-Drill-Press-Manual-FINAL-version-20.Jul_.20184.pdf"),
    ("pillar_drill", "gen1", "axminster_atdp_trade.pdf", "https://www.gustavsenas.no/media/multicase/documents/axminster/trade/s%C3%B8ylebormaskin/102552_102555_manual.pdf"),
    ("pillar_drill", "gen1", "axminster_ac285pd.pdf", "https://d1da7yrcucvk6m.cloudfront.net/sites/1282/media/3454207_105105_105112_manual.pdf?1795774799"),
    ("pillar_drill", "gen2", "sealey_pdm10b.pdf", "https://www.sealey.co.uk/content/pdfs/instructions/PDM10B%20Instructions%2020241204%20(3)._DFC1713454.pdf"),
    ("pillar_drill", "gen2", "baileigh_dp1500g.pdf", "https://personal.utdallas.edu/~dzf091000/workshop/drillpress.pdf"),
    ("mill_drill", "gen1", "sieg_x2.pdf", "https://www.sieg-machines.de/mediafiles/Sonstiges/X2.pdf"),
    ("mill_drill", "gen2", "baileigh_vmd828g.pdf", "https://assets.jpwindustries.com/m/7a46d27bf9a0b7fb/original/VMD-828G-Manual.pdf"),
    ("mill_drill", "gen2", "baileigh_vm936e1.pdf", "https://docs.travers.com/assets/pdf/87-115-093_manual.pdf"),
    ("drill_press", "gen1", "scheppach_dp16sl.pdf", "https://manuals.coolblue.be/76/scheppach-dp16sl.pdf"),
    ("drill_press", "gen1", "makita_tb131_specs.pdf", "https://makita.in/wp-content/uploads/2020/01/TB131_view.pdf"),
    ("drill_press", "gen1", "rikon_30_100.pdf", "https://rikontools.com/wp-content/uploads/manuals/30-100/30-100.pdf"),
    ("drill_press", "gen1", "delta_dp200.pdf", "https://www.mikestools.com/download/Delta_Drill_Press_Owners_Manuals/Delta_DP200.pdf"),
    ("drill_press", "gen1", "delta_17_900.pdf", "https://manuals.chudov.com/Delta-17-900-Drill-Press-Manual.pdf"),
]


def download_images(per_query=5):
    for machine, gens in IMAGE_QUERIES.items():
        for gen, queries in gens.items():
            out_dir = os.path.join("dataset", "images", machine, gen)
            os.makedirs(out_dir, exist_ok=True)
            for q in queries:
                print(f"[IMG] {machine}/{gen} -> {q}")
                crawler = BingImageCrawler(
                    storage={"root_dir": out_dir},
                    downloader_threads=4,
                    log_level=40,
                )
                crawler.crawl(keyword=q, max_num=per_query, file_idx_offset="auto")


def download_pdfs():
    headers = {"User-Agent": "Mozilla/5.0"}
    for machine, gen, filename, url in DIRECT_PDFS:
        out_dir = os.path.join("dataset", "manuals", machine, gen)
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, filename)
        if os.path.exists(path):
            continue
        try:
            print(f"[PDF] Downloading {filename}...")
            r = requests.get(url, headers=headers, timeout=30)
            r.raise_for_status()
            with open(path, "wb") as f:
                f.write(r.content)
        except Exception as e:
            print(f"  Skipped {filename}: {e}")


if __name__ == "__main__":
    download_images(per_query=5)
    download_pdfs()
    print("Done! Skim dataset/images/ to delete any off-topic thumbnails.")
