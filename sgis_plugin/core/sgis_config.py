import os
import json

from ..resource_paths import PACKAGE_ROOT

jsonpath = os.path.join(PACKAGE_ROOT, "config.json")
examplepath = os.path.join(PACKAGE_ROOT, "config.example.json")
with open(jsonpath if os.path.isfile(jsonpath) else examplepath, "r", encoding="utf-8-sig") as f:
    config = json.load(f)

estimatesPath = config["estimatesPath"]
reportsPath = config["reportsPath"]
wwwURL = config["wwwURL"]
wwwRootFolder = config["wwwRootFolder"]
potreeConverter = config["potreeConverter"]