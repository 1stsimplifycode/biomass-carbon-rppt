"""
Generate outputs/submission/jair/main.bib -- structured BibTeX data for all
40 references, hand-built from the same verified bibliographic details
already used in MANUSCRIPT_DRAFT.md's References section (each checked via
WebSearch against the publisher/DOI record earlier in this project's work;
not re-derived by parsing prose here, to avoid regex-parsing ambiguity at
this volume -- see scripts/generate_jair_submission.py for why this is a
separate, explicit data structure rather than an automatic markdown->bib
converter).

Required because JAIR mandates BibLaTeX (backend=biber, style=acmauthoryear)
with a real .bib file -- confirmed against the actual JAIR_Example_Template.tex
in the official Author Kit (downloaded 2026-07-15 from
https://www.jair.org/index.php/jair/libraryFiles/downloadPublic/6).

Usage: python scripts/generate_jair_bib.py
Output: outputs/submission/jair/main.bib
"""
from pathlib import Path

OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "submission" / "jair" / "main.bib"

# (key, entrytype, fields dict) -- fields use standard BibTeX field names.
ENTRIES = [
    ("Benjamini1995", "article", dict(
        author="Yoav Benjamini and Yosef Hochberg",
        title="Controlling the false discovery rate: a practical and powerful approach to multiple testing",
        journal="Journal of the Royal Statistical Society Series B", year="1995",
        volume="57", pages="289--300", doi="10.1111/j.2517-6161.1995.tb02031.x")),
    ("Borcard1992", "article", dict(
        author="Daniel Borcard and Pierre Legendre and Pierre Drapeau",
        title="Partialling out the spatial component of ecological variation",
        journal="Ecology", year="1992", volume="73", pages="1045--1055",
        doi="10.2307/1940179")),
    ("Breiman2001", "article", dict(
        author="Leo Breiman", title="Random forests", journal="Machine Learning",
        year="2001", volume="45", pages="5--32", doi="10.1023/A:1010933404324")),
    ("Chave2005", "article", dict(
        author="Jerome Chave and Cyrille Andalo and Sandra Brown and Michael A. Cairns and "
                "Jeffrey Q. Chambers and Diane Eamus and Hermann F{\\\"o}lster and Fran{\\c c}ois Fromard and "
                "Niro Higuchi and Takuo Kira and Jean-Pierre Lescure and Bruce W. Nelson and "
                "Hiroshi Ogawa and Helene Puig and Bernard Ri{\\'e}ra and Toshinori Yamakura",
        title="Tree allometry and improved estimation of carbon stocks and balance in tropical forests",
        journal="Oecologia", year="2005", volume="145", pages="87--99",
        doi="10.1007/s00442-005-0100-x")),
    ("Chave2009", "article", dict(
        author="Jerome Chave and David Coomes and Steven Jansen and Simon L. Lewis and "
                "Nathan G. Swenson and Amy E. Zanne",
        title="Towards a worldwide wood economics spectrum", journal="Ecology Letters",
        year="2009", volume="12", pages="351--366", doi="10.1111/j.1461-0248.2009.01285.x")),
    ("Chave2014", "article", dict(
        author="Jerome Chave and Maxime R{\\'e}jou-M{\\'e}chain and Alberto B{\\'u}rquez and "
                "Emmanuel Chidumayo and Matthew S. Colgan and Welington B. C. Delitti and "
                "Alvaro Duque and Tron Eid and Philip M. Fearnside and Rosa C. Goodman and "
                "Matieu Henry and Angelina Mart{\\'i}nez-Yr{\\'i}zar and Wilson A. Mugasha and "
                "Helene C. Muller-Landau and Maurizio Mencuccini and Brian W. Nelson and "
                "Alfred Ngomanda and Euler M. Nogueira and Edgar Ortiz-Malavassi and "
                "Raphael P{\\'e}lissier and Pierre Ploton and Casey M. Ryan and Juan G. Saldarriaga and "
                "Gaelle Vieilledent",
        title="Improved allometric models to estimate the aboveground biomass of tropical trees",
        journal="Global Change Biology", year="2014", volume="20", pages="3177--3190",
        doi="10.1111/gcb.12629")),
    ("Chavez1988", "article", dict(
        author="Pat S. Chavez", title="An improved dark-object subtraction technique for "
        "atmospheric scattering correction of multispectral data",
        journal="Remote Sensing of Environment", year="1988", volume="24", pages="459--479",
        doi="10.1016/0034-4257(88)90019-3")),
    ("Chen2016", "inproceedings", dict(
        author="Tianqi Chen and Carlos Guestrin", title="{XGBoost}: a scalable tree boosting system",
        booktitle="Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge "
        "Discovery and Data Mining", year="2016", pages="785--794",
        address="San Francisco, CA, USA", doi="10.1145/2939672.2939785")),
    ("Chevan1991", "article", dict(
        author="Albert Chevan and Michael Sutherland", title="Hierarchical partitioning",
        journal="The American Statistician", year="1991", volume="45", pages="90--96",
        doi="10.1080/00031305.1991.10475776")),
    ("Cohen1988", "book", dict(
        author="Jacob Cohen", title="Statistical Power Analysis for the Behavioral Sciences",
        edition="2", year="1988", publisher="Lawrence Erlbaum Associates",
        address="Hillsdale, NJ, USA")),
    ("Dalponte2008", "article", dict(
        author="Michele Dalponte and Lorenzo Bruzzone and Damiano Gianelle",
        title="Fusion of hyperspectral and {LiDAR} remote sensing data for classification of "
        "complex forest areas",
        journal="IEEE Transactions on Geoscience and Remote Sensing", year="2008", volume="46",
        pages="1416--1427", doi="10.1109/TGRS.2008.916480")),
    ("Efron1993", "book", dict(
        author="Bradley Efron and Robert J. Tibshirani", title="An Introduction to the Bootstrap",
        year="1993", publisher="Chapman \\& Hall", address="New York, NY, USA")),
    ("Fassnacht2016", "article", dict(
        author="Fabian E. Fassnacht and Hooman Latifi and Krzysztof Stere{\\'n}czak and "
                "Aneta Modzelewska and Michael Lefsky and Lars T. Waser and Christoph Straub and "
                "Aniruddha Ghosh",
        title="Review of studies on tree species classification from remotely sensed data",
        journal="Remote Sensing of Environment", year="2016", volume="186", pages="64--87",
        doi="10.1016/j.rse.2016.08.013")),
    ("Geirhos2020", "article", dict(
        author="Robert Geirhos and J{\\\"o}rn-Henrik Jacobsen and Claudio Michaelis and "
                "Richard Zemel and Wieland Brendel and Matthias Bethge and Felix A. Wichmann",
        title="Shortcut learning in deep neural networks",
        journal="Nature Machine Intelligence", year="2020", volume="2", pages="665--673",
        doi="10.1038/s42256-020-00257-z")),
    ("Hoerl1970", "article", dict(
        author="Arthur E. Hoerl and Robert W. Kennard",
        title="Ridge regression: biased estimation for nonorthogonal problems",
        journal="Technometrics", year="1970", volume="12", pages="55--67")),
    ("Jucker2017", "article", dict(
        author="Tommaso Jucker and John Caspersen and Jerome Chave and Cecile Antin and "
                "Nicolas Barbier and Frans Bongers and Michele Dalponte and Karin Y. van Ewijk and "
                "David I. Forrester and Matthias Haeni and Steven I. Higgins and Robert J. Holdaway and "
                "Yoshiko Iida and Craig Lorimer and Peter L. Marshall and Stephane Momo and "
                "Glenn R. Moncrieff and Pierre Ploton and Lourens Poorter and Kassim Abd Rahman and "
                "Michael Schlund and Bonaventure Sonk{\\'e} and Frank J. Sterck and Andrew T. Trugman and "
                "Vladimir A. Usoltsev and Mark C. Vanderwel and Peter Waldner and Beatrice M. M. Wedeux and "
                "Christian Wirth and Hannsjorg W{\\\"o}ll and Michael Woods and Wenhua Xiang and "
                "Niklaus E. Zimmermann and David A. Coomes",
        title="Allometric equations for integrating remote sensing imagery into forest monitoring programmes",
        journal="Global Change Biology", year="2017", volume="23", pages="177--190",
        doi="10.1111/gcb.13388")),
    ("Kaartinen2012", "article", dict(
        author="Harri Kaartinen and Juha Hyyppa and Xiaowei Yu and Mikko Vastaranta and "
                "Hannu Hyyppa and Antero Kukko and Markus Holopainen and Christian Heipke and "
                "Manuela Hirschmugl and Felix Morsdorf and Erik N{\\ae}sset and Juho Pitkanen and "
                "Sorin Popescu and Svein Solberg and Bruce Merrill Wolf and Jee-Cheng Wu",
        title="An international comparison of individual tree detection and extraction using "
        "airborne laser scanning",
        journal="Remote Sensing", year="2012", volume="4", pages="950--974", doi="10.3390/rs4040950")),
    ("Kapoor2023", "article", dict(
        author="Sayash Kapoor and Arvind Narayanan",
        title="Leakage and the reproducibility crisis in machine-learning-based science",
        journal="Patterns", year="2023", volume="4", pages="100804",
        doi="10.1016/j.patter.2023.100804")),
    ("Kaufman2012", "article", dict(
        author="Shachar Kaufman and Saharon Rosset and Claudia Perlich and Ori Stitelman",
        title="Leakage in data mining: formulation, detection, and avoidance",
        journal="ACM Transactions on Knowledge Discovery from Data", year="2012", volume="6",
        pages="1--21", doi="10.1145/2382577.2382579")),
    ("Ke2017", "inproceedings", dict(
        author="Guolin Ke and Qi Meng and Thomas Finley and Taifeng Wang and Wei Chen and "
                "Weidong Ma and Qiwei Ye and Tie-Yan Liu",
        title="{LightGBM}: a highly efficient gradient boosting decision tree",
        booktitle="Advances in Neural Information Processing Systems 30", year="2017",
        pages="3146--3154")),
    ("Lindeberg1998", "article", dict(
        author="Tony Lindeberg", title="Feature detection with automatic scale selection",
        journal="International Journal of Computer Vision", year="1998", volume="30",
        pages="79--116", doi="10.1023/A:1008045108935")),
    ("Manjunath1996", "article", dict(
        author="B. S. Manjunath and W. Y. Ma",
        title="Texture features for browsing and retrieval of image data",
        journal="IEEE Transactions on Pattern Analysis and Machine Intelligence", year="1996",
        volume="18", pages="837--842", doi="10.1109/34.531803")),
    ("Meyer2021", "article", dict(
        author="Hanna Meyer and Edzer Pebesma",
        title="Predicting into unknown space? Estimating the area of applicability of spatial "
        "prediction models",
        journal="Methods in Ecology and Evolution", year="2021", volume="12", pages="1620--1633",
        doi="10.1111/2041-210X.13650")),
    ("Mohan2017", "article", dict(
        author="Midhun Mohan and Carlos Alberto Silva and Carine Klauberg and Pashin Jat and "
                "Gabriel Catts and Adrian Cardil and Andrew Thomas Hudak and Mansanjam Dia",
        title="Individual tree detection from unmanned aerial vehicle ({UAV}) derived canopy "
        "height model in an open canopy mixed conifer forest",
        journal="Forests", year="2017", volume="8", pages="340", doi="10.3390/f8090340")),
    ("NEON", "misc", dict(
        author="{National Ecological Observatory Network [NEON]}",
        title="Woody plant vegetation structure (DP1.10098.001)",
        year="n.d.", note="NSF NEON, Boulder, CO, USA",
        url="https://data.neonscience.org/data-products/DP1.10098.001")),
    ("Ojala2010", "article", dict(
        author="Markus Ojala and Gemma C. Garriga",
        title="Permutation tests for studying classifier performance",
        journal="Journal of Machine Learning Research", year="2010", volume="11",
        pages="1833--1863", url="https://www.jmlr.org/papers/v11/ojala10a.html")),
    ("Pearl2009", "book", dict(
        author="Judea Pearl", title="Causality: Models, Reasoning and Inference", edition="2",
        year="2009", publisher="Cambridge University Press", address="Cambridge, UK")),
    ("Pedregosa2011", "article", dict(
        author="Fabian Pedregosa and Ga{\\\"e}l Varoquaux and Alexandre Gramfort and Vincent Michel and "
                "Bertrand Thirion and Olivier Grisel and Mathieu Blondel and Peter Prettenhofer and "
                "Ron Weiss and Vincent Dubourg and Jake Vanderplas and Alexandre Passos and "
                "David Cournapeau and Matthieu Brucher and Matthieu Perrot and Edouard Duchesnay",
        title="Scikit-learn: machine learning in {Python}",
        journal="Journal of Machine Learning Research", year="2011", volume="12",
        pages="2825--2830", url="https://arxiv.org/abs/1201.0490")),
    ("Ploton2020", "article", dict(
        author="Pierre Ploton and Fr{\\'e}d{\\'e}ric Mortier and Maxime R{\\'e}jou-M{\\'e}chain and "
                "Nicolas Barbier and Nicolas Picard and Vivien Rossi and Carsten Dormann and "
                "Guillaume Cornu and Georges Viennois and Nicolas Bayol and Alexei Lyapustin and "
                "Sylvie Gourlet-Fleury and Raphael P{\\'e}lissier",
        title="Spatial validation reveals poor predictive performance of large-scale ecological "
        "mapping models",
        journal="Nature Communications", year="2020", volume="11", pages="4540",
        doi="10.1038/s41467-020-18321-y")),
    ("Popescu2011", "article", dict(
        author="Sorin C. Popescu",
        title="Satellite lidar vs. small footprint airborne lidar: comparing accuracy of tree "
        "height estimation",
        journal="Photogrammetric Engineering and Remote Sensing", year="2011", volume="77",
        pages="549--560")),
    ("Ramachandra2017", "article", dict(
        author="T. V. Ramachandra and Bharath H. Aithal and Gouri Kulkarni and S. Vinay",
        title="Green spaces in {Bengaluru}: quantification through geospatial techniques",
        journal="Indian Forester", year="2017", volume="143", pages="307--320")),
    ("Reiersen2022", "inproceedings", dict(
        author="Gyri Reiersen and David Dao and Bj{\\\"o}rn L{\\\"u}tjens and Konstantin Klemmer and "
                "Kenza Amara and Attila Steinegger and Ce Zhang and Xiaoxiang Zhu",
        title="{ReforesTree}: a dataset for estimating tropical forest carbon stock with deep "
        "learning and aerial imagery",
        booktitle="Proceedings of the AAAI Conference on Artificial Intelligence", year="2022",
        volume="36", pages="12119--12125", doi="10.1609/aaai.v36i11.21471")),
    ("Roberts2017", "article", dict(
        author="David R. Roberts and Volker Bahn and Simone Ciuti and Mark S. Boyce and Jane Elith and "
                "Gurutzeta Guillera-Arroita and Severin Hauenstein and Jose J. Lahoz-Monfort and "
                "Boris Schr{\\\"o}der and Wilfried Thuiller and David I. Warton and Brian A. Wintle and "
                "Florian Hartig and Carsten F. Dormann",
        title="Cross-validation strategies for data with temporal, spatial, hierarchical, or "
        "phylogenetic structure",
        journal="Ecography", year="2017", volume="40", pages="913--929", doi="10.1111/ecog.02881")),
    ("Seibold1979", "article", dict(
        author="David R. Seibold and Robert D. McPhee",
        title="Commonality analysis: a method for decomposing explained variance in multiple "
        "regression analyses",
        journal="Human Communication Research", year="1979", volume="5", pages="355--365",
        doi="10.1111/j.1468-2958.1979.tb00649.x")),
    ("Vincent1991", "article", dict(
        author="Luc Vincent and Pierre Soille",
        title="Watersheds in digital spaces: an efficient algorithm based on immersion simulations",
        journal="IEEE Transactions on Pattern Analysis and Machine Intelligence", year="1991",
        volume="13", pages="583--598", doi="10.1109/34.87344")),
    ("Weinstein2021", "article", dict(
        author="Ben G. Weinstein and Sergio Marconi and Stephanie A. Bohlman and Alina Zare and "
                "Ethan P. White",
        title="A benchmark dataset for individual tree crown delineation in co-registered "
        "airborne {RGB}, {LiDAR} and hyperspectral imagery from the National Ecological "
        "Observation Network",
        journal="PLOS Computational Biology", year="2021", volume="17", pages="e1009180",
        doi="10.1371/journal.pcbi.1009180")),
    ("White2016", "article", dict(
        author="Joanne C. White and Nicholas C. Coops and Michael A. Wulder and Mikko Vastaranta and "
                "Thomas Hilker and Piotr Tompalski",
        title="Remote sensing technologies for enhancing forest inventories: a review",
        journal="Canadian Journal of Remote Sensing", year="2016", volume="42", pages="619--641",
        doi="10.1080/07038992.2016.1207484")),
    ("Woebbecke1995", "article", dict(
        author="D. M. Woebbecke and G. E. Meyer and K. Von Bargen and D. A. Mortensen",
        title="Color indices for weed identification under various soil, residue, and lighting "
        "conditions",
        journal="Transactions of the ASAE", year="1995", volume="38", pages="259--269")),
    ("Yu2011", "article", dict(
        author="Xiaowei Yu and Juha Hyyppa and Mikko Vastaranta and Markus Holopainen and "
                "Risto Viitala",
        title="Predicting individual tree attributes from airborne laser point clouds based on "
        "the random forests technique",
        journal="ISPRS Journal of Photogrammetry and Remote Sensing", year="2011", volume="66",
        pages="28--37", doi="10.1016/j.isprsjprs.2010.08.003")),
    ("Zou2005", "article", dict(
        author="Hui Zou and Trevor Hastie",
        title="Regularization and variable selection via the elastic net",
        journal="Journal of the Royal Statistical Society Series B", year="2005", volume="67",
        pages="301--320", doi="10.1111/j.1467-9868.2005.00503.x")),
]


def format_entry(key, entrytype, fields):
    lines = [f"@{entrytype}{{{key},"]
    for fname, fval in fields.items():
        lines.append(f"  {fname:<10}= {{{fval}}},")
    lines.append("}")
    return "\n".join(lines)


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    blocks = [format_entry(k, t, f) for k, t, f in ENTRIES]
    OUT_PATH.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    print(f"Saved {len(ENTRIES)} entries to {OUT_PATH}")


if __name__ == "__main__":
    main()
