"""Which species count as what, and which are expected where."""

from functools import lru_cache

import numpy as np
from scan import MODELS

RAPTOR_GENERA = {
    "Accipiter", "Astur", "Buteo", "Parabuteo", "Falco", "Haliaeetus", "Aquila", "Clanga", "Nisaetus",
    "Circus", "Milvus", "Haliastur", "Pandion", "Bubo", "Strix", "Asio", "Tyto"}
ANY_RAPTOR_WORDS = (
    "owl", "hawk", "eagle", "falcon", "kestrel", "osprey", "harrier", "buzzard", "goshawk", "kite",
    "merlin", "vulture", "hobby", "condor", "caracara", "shikra", "besra")
NOT_RAPTORS = ("nighthawk", "owlet-nightjar", "hawk-cuckoo", "cowl", "fowl")
JAY_GENERA = {"Cyanocitta", "Garrulus", "Aphelocoma", "Gymnorhinus", "Perisoreus", "Cyanocorax"}
SONGBIRD_GENERA = set("""
    Turdus Catharus Hylocichla Ixoreus Myadestes Sialia Zoothera Geokichla Cardinalis Pheucticus Passerina
    Piranga Spiza Poecile Baeolophus Parus Cyanistes Periparus Lophophanes Aegithalos Psaltriparus Auriparus
    Thryothorus Troglodytes Cistothorus Thryomanes Salpinctes Catherpes Campylorhynchus Melospiza Spizella
    Zonotrichia Passerella Junco Pipilo Melozone Aimophila Passerculus Pooecetes Ammodramus Chondestes
    Peucaea Amphispiza Artemisiospiza Setophaga Geothlypis Mniotilta Seiurus Parkesia Cardellina Leiothlypis
    Oreothlypis Vermivora Protonotaria Helmitheros Limnothlypis Icteria Vireo Sitta Certhia Regulus Corthylio
    Polioptila Haemorhous Spinus Carduelis Chloris Fringilla Pyrrhula Loxia Coccothraustes Acanthis Linaria
    Serinus Pinicola Passer Agelaius Molothrus Quiscalus Euphagus Icterus Sturnella Dolichonyx Sayornis
    Contopus Empidonax Myiarchus Tyrannus Pyrocephalus Pitangus Phylloscopus Sylvia Curruca Acrocephalus
    Hippolais Cettia Locustella Cisticola Erithacus Luscinia Phoenicurus Saxicola Oenanthe Muscicapa Ficedula
    Prunella Motacilla Anthus Alauda Lullula Galerida Eremophila Emberiza Plectrophenax Calcarius Hirundo
    Riparia Delichon Progne Tachycineta Petrochelidon Stelgidopteryx Bombycilla Chamaea Pycnonotus Hypsipetes
    Rhipidura Malurus Manorina Anthochaera Lichenostomus Ptilotula Meliphaga Philemon Grallina Pachycephala
    Colluricincla Copsychus Zosterops Horornis Orthotomus Prinia Pardalotus Acanthiza Gerygone Sericornis
""".split())


class Species:
    """Index sets over BirdNET's 6,522 labels."""

    def __init__(self):
        lines = (MODELS / "BirdNET_GLOBAL_6K_V2.4_Labels.txt").read_text().splitlines()
        self.scientific, self.common = zip(*(line.split("_", 1) for line in lines))
        genus = [name.split(" ")[0] for name in self.scientific]
        self.raptor = self.where(g in RAPTOR_GENERA for g in genus)
        self.any_raptor = self.where(self.sounds_like_raptor(c) for c in self.common) | self.raptor
        self.songbird = self.where(g in SONGBIRD_GENERA for g in genus)
        self.jay = self.where(g in JAY_GENERA for g in genus)
        self.corvus = self.where(g == "Corvus" for g in genus)

    @staticmethod
    def where(flags) -> np.ndarray:
        return np.fromiter(flags, bool)

    @staticmethod
    def sounds_like_raptor(common: str) -> bool:
        name = common.lower()
        return any(w in name for w in ANY_RAPTOR_WORDS) and not any(w in name for w in NOT_RAPTORS)


class RangeModel:
    """BirdNET's own location model: the highest expectation over the year."""

    EXPECTED = 0.03

    def __init__(self):
        import tflite_runtime.interpreter as tflite

        self.net = tflite.Interpreter(
            model_path=str(MODELS / "BirdNET_GLOBAL_6K_V2.4_MData_Model_V2_FP16.tflite"), num_threads=1)
        self.net.allocate_tensors()
        self.input = self.net.get_input_details()[0]["index"]
        self.output = self.net.get_output_details()[0]["index"]
        self.best = lru_cache(maxsize=None)(self._best)

    def _best(self, lat: float, lng: float) -> np.ndarray:
        best = np.zeros(6522, np.float32)
        for week in range(1, 49, 2):
            self.net.set_tensor(self.input, np.array([[lat, lng, week]], np.float32))
            self.net.invoke()
            best = np.maximum(best, self.net.get_tensor(self.output)[0])
        return best

    def expects(self, species: int, lat: float, lng: float) -> bool:
        return bool(self.best(round(lat, 1), round(lng, 1))[species] >= self.EXPECTED)
