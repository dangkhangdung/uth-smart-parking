BRANDS = (
    "Honda", "Yamaha", "Suzuki", "SYM", "Piaggio", "Vespa", "Kymco", "Kawasaki",
    "VinFast", "Dat Bike", "Yadea", "Pega", "Dibao", "DK Bike", "Selex Motors",
    "Aprilia", "Bajaj", "Benda", "Benelli", "BMW Motorrad", "Brixton", "BSA", "CFMoto", "Daelim", "Ducati",
    "Fantic", "GasGas", "GPX", "Haojue", "Harley-Davidson", "Hero", "Husqvarna", "Hyosung",
    "Indian Motorcycle", "Keeway", "Kove", "KSR Moto", "KTM", "Lambretta", "Lifan",
    "Loncin", "MBP", "Moto Guzzi", "Moto Morini", "MV Agusta", "NIU",
    "Norton", "QJMotor", "Royal Enfield", "Super Soco",
    "SWM", "Talaria", "Triumph", "TVS", "UM Motorcycles", "Ural",
    "Voge", "Wuyang-Honda", "Zongshen", "Zontes", "Zero Motorcycles",
)

MODELS_BY_BRAND = {
    "Honda": (
        "Vario", "Vario 125", "Vario 150", "Vario 160", "Vision", "Air Blade", "Lead",
        "SH", "SH Mode", "SH350i", "PCX", "ADV160", "ADV350", "Wave", "Wave Alpha",
        "Wave RSX", "Blade", "Future", "Winner X", "Winner R", "Sonic", "Dream",
        "Super Cub", "Monkey", "Dax", "CB150R", "CB350 H’ness", "CB650R", "CBR150R",
        "CBR650R", "Rebel", "Africa Twin", "Transalp",
    ),
    "Yamaha": (
        "Sirius", "Jupiter", "Jupiter Finn", "Exciter", "Janus", "Grande", "FreeGo",
        "Latte", "NVX", "NMAX", "LEXi", "PG-1", "Nouvo", "Fino", "Mio", "XMAX",
        "TMAX", "YZF-R15", "YZF-R3", "YZF-R7", "MT-15", "MT-03", "MT-07",
        "MT-09", "XS155R", "XSR900", "Ténéré 700",
    ),
    "Suzuki": (
        "Raider", "Satria", "Axelo", "Viva", "Hayate", "Address", "Impulse", "Burgman",
        "Gixxer", "GSX-R150", "GSX-S150", "GSX-S1000", "Bandit", "V-Strom",
    ),
    "SYM": ("Attila", "Elegant", "Galaxy", "Angela", "Elite", "Shark", "Tuscany", "Passing"),
    "Piaggio": ("Liberty", "Medley", "Zip", "Fly", "Beverly"),
    "Vespa": ("Sprint", "Primavera", "GTS", "GTV", "LX", "S"),
    "Kymco": ("Like", "Agility", "Candy", "People", "AK 550"),
    "Kawasaki": ("Ninja 400", "Ninja 500", "Ninja 650", "ZX-25R", "ZX-4R", "Z400", "Z650", "Z900", "Versys"),
    "VinFast": ("Klara", "Feliz", "Evo", "Vento", "Theon"),
    "Dat Bike": ("Weaver", "Quantum"),
    "Aprilia": ("RS 457", "RS 660", "Tuono 660", "SR GT"),
    "Benelli": ("TNT", "TRK", "Leoncino", "Imperiale"),
    "BMW Motorrad": ("G 310 R", "G 310 GS", "R 1250 GS", "R 1300 GS", "S 1000 RR"),
    "Ducati": ("Monster", "Scrambler", "Panigale", "Multistrada", "Diavel"),
    "KTM": ("Duke", "RC", "Adventure"),
    "Royal Enfield": ("Classic 350", "Meteor 350", "Himalayan", "Interceptor 650"),
    "Triumph": ("Bonneville", "Trident 660", "Street Triple", "Tiger", "Speed 400"),
}

MODEL_OPTIONS = {
    f"model:{brand}:{model}": (brand, model)
    for brand, models in MODELS_BY_BRAND.items()
    for model in models
}
VEHICLE_OPTIONS = (
    [(brand, brand) for brand in BRANDS]
    + [(key, f"{model} · {brand}") for key, (brand, model) in MODEL_OPTIONS.items()]
    + [("other", "Hãng khác")]
)
